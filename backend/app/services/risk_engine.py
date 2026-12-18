"""Rule-based privacy risk engine, evidence validator, graph builder, and DPDP rights generator."""

from __future__ import annotations

import uuid
from typing import Optional

from ..schemas import (
    AlternativeApp,
    AnalysisRequest,
    DataFlowEdge,
    DataFlowNode,
    DataSharingGraph,
    DpdpActionItem,
    EvidenceFinding,
    PermissionMismatch,
    ScoreBreakdown,
)
from .catalog import ALTERNATIVE_APPS_DB, PERMISSION_CATALOG
from .nlp_preprocessor import PreprocessedPolicy


PERMISSION_POLICY_KEYWORDS: dict[str, tuple[str, ...]] = {
    "ACCESS_FINE_LOCATION": ("precise gps", "gps", "location", "geolocation"),
    "ACCESS_COARSE_LOCATION": ("approximate", "city-level location", "location"),
    "READ_CONTACTS": ("contact", "phonebook", "address book", "referral"),
    "READ_SMS": ("sms", "otp", "verification message"),
    "READ_CALL_LOG": ("call log", "call history", "call metadata"),
    "CAMERA": ("camera", "qr", "scan", "torch", "flash", "photo"),
    "RECORD_AUDIO": ("microphone", "audio", "voice"),
    "READ_MEDIA_IMAGES": ("photo", "image", "media", "gallery"),
    "BODY_SENSORS": ("heart rate", "sleep", "body sensor", "health", "step"),
    "BLUETOOTH_SCAN": ("bluetooth", "wearable", "nearby"),
    "POST_NOTIFICATIONS": ("notification", "reminder", "alert"),
    "GET_ACCOUNTS": ("account", "device identifier", "email", "identity"),
}


def find_best_quote(sentences: list[str], keywords: tuple[str, ...]) -> Optional[str]:
    """Return a verbatim policy sentence matching any keyword for evidence grounding."""
    for sent in sentences:
        s_low = sent.lower()
        if any(kw in s_low for kw in keywords):
            return sent[:280]
    return None


def analyze_permissions(
    app_category: str,
    permissions: list[str],
    preprocessed: PreprocessedPolicy,
) -> tuple[list[PermissionMismatch], int]:
    """Evaluate requested permissions against app category and declared policy purposes."""
    results: list[PermissionMismatch] = []
    penalty = 0

    for perm in permissions:
        meta = PERMISSION_CATALOG.get(
            perm,
            {
                "label": perm.replace("_", " ").title(),
                "sensitivity": "medium",
                "risk_weight": 10,
                "typical_categories": set(),
                "revocation_tip": f"Settings > Apps > [App Name] > Permissions > Review {perm}.",
            },
        )
        keywords = PERMISSION_POLICY_KEYWORDS.get(perm, (perm.lower().replace("_", " "),))
        quote = find_best_quote(preprocessed.sentences, keywords)
        is_typical = app_category in meta["typical_categories"]
        sensitivity = meta["sensitivity"]
        weight = meta["risk_weight"]

        if perm == "CAMERA" and app_category == "General Utility" and "torch" in preprocessed.cleaned_text.lower():
            # Torch apps may legitimately need camera flash hardware, though full camera access warrants caution
            is_typical = True

        if not is_typical and sensitivity == "high":
            status = "mismatch"
            risk_level = "high"
            penalty += weight + 8
            reason = (
                f"{meta['label']} is high-sensitivity and unexpected for a '{app_category}' app."
            )
            if quote:
                reason += " The policy mentions this data, suggesting broad collection beyond core utility."
            else:
                reason += " No clear justification was found in the declared privacy policy."
        elif not quote and sensitivity in ("high", "medium"):
            status = "unclear"
            risk_level = "medium" if sensitivity == "medium" else "high"
            penalty += weight + 4
            reason = (
                f"App requests {meta['label']}, but the policy text does not clearly explain why or how it is used."
            )
        elif not is_typical and sensitivity == "medium":
            status = "excessive"
            risk_level = "medium"
            penalty += weight
            reason = (
                f"{meta['label']} is not strictly essential for most '{app_category}' workflows; verify optionality."
            )
        else:
            status = "justified"
            risk_level = "low"
            penalty += max(2, weight // 4)
            reason = (
                f"Consistent with '{app_category}' functionality and referenced in the declared policy."
            )

        results.append(
            PermissionMismatch(
                permission=perm,
                label=meta["label"],
                risk_level=risk_level,
                status=status,
                reason=reason,
                policy_evidence_quote=quote,
                revocation_tip=meta["revocation_tip"],
            )
        )

    perm_score = min(100, int((penalty / max(len(permissions), 1)) * 3.4) if permissions else 18)
    return results, perm_score


def evaluate_policy_rules(
    request: AnalysisRequest,
    preprocessed: PreprocessedPolicy,
    perm_results: list[PermissionMismatch],
    perm_score: int,
) -> tuple[list[EvidenceFinding], ScoreBreakdown, int, str]:
    """Run deterministic DPDP & privacy risk rules with verbatim policy evidence."""
    lower = preprocessed.cleaned_text.lower()
    sents = preprocessed.sentences
    findings: list[EvidenceFinding] = []

    sharing_risk = 12
    retention_risk = 15
    dpdp_risk = 15

    # Rule 1: Permission-purpose mismatch summary
    mismatches = [p for p in perm_results if p.status in ("mismatch", "excessive")]
    if mismatches:
        names = ", ".join(m.label for m in mismatches[:4])
        findings.append(
            EvidenceFinding(
                id="rule-perm-mismatch",
                title=f"Potential Permission–Purpose Mismatch ({len(mismatches)} flagged)",
                category="Permission Analysis",
                severity="high" if any(m.status == "mismatch" for m in mismatches) else "medium",
                summary=(
                    f"Requested permissions ({names}) appear broader than expected for '{request.app_category}'."
                ),
                policy_quote=mismatches[0].policy_evidence_quote,
                recommendation="Revoke non-essential permissions in device settings before granting ongoing access.",
            )
        )

    # Rule 2: Sale or Data Broker / Ad-Tech Sharing
    if any(k in lower for k in ("sell", "data broker", "advertising network", "adpulse", "tracksphere", "meta pixel", "ad-tech")):
        sharing_risk += 58
        quote = find_best_quote(
            sents,
            ("sell", "data broker", "advertising network", "adpulse", "tracksphere", "meta pixel", "ad-tech"),
        )
        findings.append(
            EvidenceFinding(
                id="rule-adtech-broker",
                title="Third-Party Ad-Tech & Data Broker Sharing Declared",
                category="Data Sharing",
                severity="high",
                summary=(
                    "The policy declares sharing or selling identifiers, usage, or behavioural data with external "
                    "advertising networks, analytics SDKs, or data brokers."
                ),
                policy_quote=quote,
                recommendation="Avoid sharing sensitive contacts/location and withdraw optional marketing consent.",
            )
        )
    elif any(k in lower for k in ("third-party", "third party", "marketing", "lending partner", "affiliates")):
        sharing_risk += 34
        quote = find_best_quote(sents, ("third-party", "third party", "marketing", "lending partner", "affiliates"))
        findings.append(
            EvidenceFinding(
                id="rule-third-party",
                title="Commercial Affiliate / Partner Sharing",
                category="Data Sharing",
                severity="medium",
                summary="Personal or transaction data may be shared with external commercial or marketing partners.",
                policy_quote=quote,
                recommendation="Review opt-out toggles for promotional cross-selling and partner offers.",
            )
        )
    elif "do not sell" in lower or "solely" in lower:
        findings.append(
            EvidenceFinding(
                id="rule-minimal-sharing",
                title="Limited Third-Party Sharing Declared",
                category="Data Sharing",
                severity="low",
                summary="The policy states data is not sold and limits sharing to essential infrastructure or explicit consent.",
                policy_quote=find_best_quote(sents, ("do not sell", "solely")),
                recommendation="Periodic verification of privacy settings is still advisable.",
            )
        )

    # Rule 3: Background location / behavioural profiling
    if any(k in lower for k in ("background", "continuously", "behavioural", "behavioral", "imei")):
        sharing_risk += 20
        quote = find_best_quote(sents, ("background", "continuously", "behavioural", "behavioral", "imei"))
        findings.append(
            EvidenceFinding(
                id="rule-continuous-tracking",
                title="Continuous Background Tracking or Persistent Identifiers",
                category="Collection & Profiling",
                severity="high",
                summary="Policy indicates continuous background collection, persistent hardware IDs (e.g. IMEI), or behavioural profiling.",
                policy_quote=quote,
                recommendation="Set Location permission to 'Only while using the app' or revoke it.",
            )
        )

    # Rule 4: Retention clarity & indefinite storage
    if any(k in lower for k in ("indefinitely", "as long as commercially useful")):
        retention_risk += 62
        quote = find_best_quote(sents, ("indefinitely", "commercially useful"))
        findings.append(
            EvidenceFinding(
                id="rule-indefinite-retention",
                title="Indefinite or Open-Ended Data Retention",
                category="Retention",
                severity="high",
                summary="No fixed deletion timeline is specified; data may be retained indefinitely or as long as commercially useful.",
                policy_quote=quote,
                recommendation="Submit a formal DPDP data erasure request if you stop using the application.",
            )
        )
    elif "retention" not in lower and "retain" not in lower and "delete" not in lower:
        retention_risk += 45
        findings.append(
            EvidenceFinding(
                id="rule-missing-retention",
                title="Missing Retention Duration Disclosure",
                category="Retention",
                severity="medium",
                summary="The policy text does not clearly specify how long personal data is stored.",
                policy_quote=None,
                recommendation="Ask the provider's grievance contact for their specific data retention schedule.",
            )
        )
    else:
        quote = find_best_quote(sents, ("retain", "retention", "hours", "years"))
        if "10 years" in lower or "5 years" in lower:
            retention_risk += 24
            findings.append(
                EvidenceFinding(
                    id="rule-long-retention",
                    title="Extended Multi-Year Retention Period",
                    category="Retention",
                    severity="medium",
                    summary="Data is retained for multiple years (statutory or post-closure), though a timeframe is disclosed.",
                    policy_quote=quote,
                    recommendation="Separate statutory records from optional marketing data when requesting erasure.",
                )
            )
        else:
            findings.append(
                EvidenceFinding(
                    id="rule-clear-retention",
                    title="Clear Erasure / Retention Window Stated",
                    category="Retention",
                    severity="low",
                    summary="The policy discloses bounded retention or user-triggered deletion timelines.",
                    policy_quote=quote,
                    recommendation="Use in-app privacy controls to verify deletion when closing an account.",
                )
            )

    # Rule 5: DPDP Act 2023 Readiness (Consent withdrawal, erasure, grievance officer)
    has_withdrawal = any(k in lower for k in ("withdraw consent", "opt out", "opt-out", "revoke"))
    has_erasure = any(k in lower for k in ("erasure", "delete", "deletion")) and "no direct" not in lower and "no automated deletion" not in lower
    has_grievance = bool(preprocessed.extracted_info.grievance_contacts) or "grievance" in lower or "dpo" in lower

    if not has_withdrawal:
        dpdp_risk += 30
        findings.append(
            EvidenceFinding(
                id="rule-no-withdrawal",
                title="Unclear Consent Withdrawal Mechanism",
                category="DPDP Rights",
                severity="high",
                summary="No straightforward mechanism to withdraw consent (DPDP Act 2023 Section 6) was detected.",
                policy_quote=find_best_quote(sents, ("no direct", "agree to all future", "consent")),
                recommendation="Use the generated DPDP Consent Withdrawal notice and revoke OS permissions directly.",
            )
        )
    if not has_erasure:
        dpdp_risk += 30
        findings.append(
            EvidenceFinding(
                id="rule-no-erasure",
                title="Weak or Missing Data Erasure Process",
                category="DPDP Rights",
                severity="high",
                summary="Self-service or clear erasure procedures (DPDP Act 2023 Section 12) are absent or restricted.",
                policy_quote=find_best_quote(sents, ("deletion", "erasure", "anonymized")),
                recommendation="Send the pre-drafted Data Erasure Request email to the listed contact.",
            )
        )
    if not has_grievance:
        dpdp_risk += 20
        findings.append(
            EvidenceFinding(
                id="rule-no-grievance",
                title="No Dedicated Grievance Officer / DPO Listed",
                category="DPDP Rights",
                severity="medium",
                summary="No dedicated Grievance Officer or Data Protection Officer contact was identified.",
                policy_quote=None,
                recommendation="Look up the publisher's store developer email before sharing personal data.",
            )
        )

    if has_withdrawal and has_erasure and has_grievance:
        findings.append(
            EvidenceFinding(
                id="rule-dpdp-ready",
                title="DPDP Core Rights & Grievance Contact Disclosed",
                category="DPDP Rights",
                severity="low",
                summary="Policy references consent withdrawal, erasure rights, and a grievance/DPO contact.",
                policy_quote=find_best_quote(sents, ("grievance", "dpo", "dpdp", "erasure")),
                recommendation="Keep a copy of your consent preferences and exercise erasure when no longer needed.",
            )
        )

    sharing_risk = min(100, sharing_risk)
    retention_risk = min(100, retention_risk)
    dpdp_risk = min(100, dpdp_risk)

    overall = int(
        round(
            perm_score * 0.30
            + sharing_risk * 0.30
            + retention_risk * 0.20
            + dpdp_risk * 0.20
        )
    )
    overall = max(5, min(98, overall))

    if overall >= 75:
        tier = "Critical"
    elif overall >= 55:
        tier = "High"
    elif overall >= 32:
        tier = "Moderate"
    else:
        tier = "Low"

    breakdown = ScoreBreakdown(
        permission_risk=perm_score,
        data_sharing_risk=sharing_risk,
        retention_transparency_risk=retention_risk,
        dpdp_readiness_risk=dpdp_risk,
    )
    return findings, breakdown, overall, tier


def build_data_sharing_graph(
    request: AnalysisRequest,
    preprocessed: PreprocessedPolicy,
    perm_results: list[PermissionMismatch],
) -> DataSharingGraph:
    """Construct nodes and edges for interactive React Flow data-sharing visualization."""
    nodes: list[DataFlowNode] = []
    edges: list[DataFlowEdge] = []

    app_id = "node-app"
    nodes.append(
        DataFlowNode(
            id=app_id,
            label=request.app_name,
            node_type="app",
            risk_level="info",
            detail=f"Category: {request.app_category}",
        )
    )

    # Top permissions (up to 4)
    for idx, perm in enumerate(perm_results[:4]):
        p_id = f"node-perm-{idx}"
        nodes.append(
            DataFlowNode(
                id=p_id,
                label=perm.label,
                node_type="permission",
                risk_level=perm.risk_level,
                detail=f"Status: {perm.status}",
            )
        )
        edges.append(
            DataFlowEdge(
                id=f"edge-app-perm-{idx}",
                source=app_id,
                target=p_id,
                label="requests",
                animated=perm.status in ("mismatch", "excessive"),
            )
        )

    # Data collected nodes (up to 4)
    data_items = preprocessed.extracted_info.data_collected[:4] or ["General Usage & Account Info"]
    for idx, d_label in enumerate(data_items):
        d_id = f"node-data-{idx}"
        nodes.append(
            DataFlowNode(
                id=d_id,
                label=d_label,
                node_type="data",
                risk_level="medium" if "Location" in d_label or "Contact" in d_label or "SMS" in d_label else "info",
                detail="Declared in privacy policy",
            )
        )
        # Connect from relevant permission if available, else app
        src = f"node-perm-{idx % len(perm_results[:4])}" if perm_results else app_id
        edges.append(
            DataFlowEdge(
                id=f"edge-perm-data-{idx}",
                source=src,
                target=d_id,
                label="collects",
            )
        )

    # Purposes (up to 3)
    purposes = preprocessed.extracted_info.declared_purposes[:3] or ["App Service Delivery"]
    for idx, p_label in enumerate(purposes):
        pur_id = f"node-purpose-{idx}"
        is_ad = "Advertising" in p_label or "Profiling" in p_label
        nodes.append(
            DataFlowNode(
                id=pur_id,
                label=p_label,
                node_type="purpose",
                risk_level="high" if is_ad else "low",
                detail="Declared processing purpose",
            )
        )
        src = f"node-data-{idx % len(data_items)}"
        edges.append(
            DataFlowEdge(
                id=f"edge-data-purpose-{idx}",
                source=src,
                target=pur_id,
                label="used for",
                animated=is_ad,
            )
        )

    # Third-party sharing recipients (up to 3)
    recipients = preprocessed.extracted_info.third_party_sharing[:3] or ["No External Ad-Tech Disclosed"]
    for idx, r_label in enumerate(recipients):
        r_id = f"node-tp-{idx}"
        high_risk_tp = any(w in r_label for w in ("Broker", "Advertising", "Ad-Tech", "Pixel", "TrackSphere", "AdPulse"))
        nodes.append(
            DataFlowNode(
                id=r_id,
                label=r_label,
                node_type="third_party",
                risk_level="high" if high_risk_tp else ("low" if "No External" in r_label else "medium"),
                detail="Third-party recipient / processor",
            )
        )
        src = f"node-purpose-{idx % len(purposes)}"
        edges.append(
            DataFlowEdge(
                id=f"edge-purpose-tp-{idx}",
                source=src,
                target=r_id,
                label="shared with" if "No External" not in r_label else "boundary",
                animated=high_risk_tp,
            )
        )

    return DataSharingGraph(nodes=nodes, edges=edges)


def build_dpdp_actions(
    request: AnalysisRequest,
    preprocessed: PreprocessedPolicy,
    perm_results: list[PermissionMismatch],
) -> DpdpActionItem:
    """Generate actionable Android revocation steps and India DPDP Act 2023 rights templates."""
    contact = (
        preprocessed.extracted_info.grievance_contacts[0]
        if preprocessed.extracted_info.grievance_contacts
        else "[Insert App Grievance Officer / DPO Email]"
    )
    user_name = request.user_name or "[Your Full Name]"
    user_email = request.user_email or "[Your Registered Email]"

    revocation_steps = [
        p.revocation_tip.replace("[App Name]", request.app_name)
        for p in perm_results
        if p.status in ("mismatch", "excessive", "unclear")
    ]
    if not revocation_steps:
        revocation_steps = [
            f"Open Android Settings > Apps > {request.app_name} > Permissions to periodically audit granted access.",
            "Enable 'Pause app activity if unused' in App Info so idle permissions auto-reset.",
        ]

    consent_steps = [
        f"Open {request.app_name} > Settings / Privacy Controls and disable personalized ads or optional data sharing.",
        f"Send a written consent withdrawal notice to {contact} citing Section 6(4) of the Digital Personal Data Protection (DPDP) Act, 2023.",
        "If no response is received within the statutory grievance window, escalate to the Data Protection Board of India portal.",
    ]

    subject = f"DPDP Act 2023 Request: Consent Withdrawal & Personal Data Erasure – {request.app_name}"
    body = (
        f"To the Grievance Officer / Data Protection Officer,\n"
        f"{request.app_name}\n\n"
        f"Subject: Withdrawal of Consent and Request for Erasure of Personal Data under the DPDP Act, 2023\n\n"
        f"Dear Sir/Madam,\n\n"
        f"I am writing as a Data Principal regarding my account associated with {user_email} on {request.app_name}.\n\n"
        f"Pursuant to Section 6(4) (Right to Withdraw Consent) and Section 12 (Right to Correction and Erasure of Personal Data) "
        f"of the Digital Personal Data Protection Act, 2023, I hereby:\n"
        f"1. Withdraw my consent for all non-essential, promotional, advertising, profiling, and third-party data sharing.\n"
        f"2. Request complete erasure of my personal data that is no longer required for mandatory statutory retention.\n"
        f"3. Request written confirmation of erasure and notification to any Data Processors / third parties with whom my data was shared.\n\n"
        f"Please acknowledge this grievance under Section 13 of the Act and confirm completion.\n\n"
        f"Sincerely,\n{user_name}\nEmail: {user_email}"
    )

    return DpdpActionItem(
        grievance_officer_contact=contact,
        dpdp_sections_applicable=[
            "Section 5 & 6 – Notice and Free, Specific, Informed Consent",
            "Section 6(4) – Right to Withdraw Consent",
            "Section 8(7) – Erasure upon Consent Withdrawal / Purpose Completion",
            "Section 12 – Right to Correction and Erasure",
            "Section 13 – Right of Grievance Redressal",
        ],
        permission_revocation_steps=revocation_steps,
        consent_withdrawal_steps=consent_steps,
        data_erasure_email_subject=subject,
        data_erasure_email_body=body,
    )


def get_alternative_apps(app_category: str, current_app_name: str) -> list[AlternativeApp]:
    """Return comparatively transparent alternatives for the given category."""
    raw = ALTERNATIVE_APPS_DB.get(app_category) or ALTERNATIVE_APPS_DB["General Utility"]
    alternatives = [
        AlternativeApp(**item)
        for item in raw
        if item["name"].lower() != current_app_name.lower()
    ]
    return alternatives


def make_report_id() -> str:
    return f"sakhi-{uuid.uuid4().hex[:8]}"
