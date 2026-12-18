"""Multilingual report localization and deterministic Q&A fallback for 6 Indian & English languages."""

from __future__ import annotations

from ..schemas import (
    AssistantQuestionRequest,
    AssistantResponse,
    EvidenceFinding,
    LocalizedContent,
    PermissionMismatch,
    SupportedLanguage,
)
from .gemini_analyzer import LANGUAGE_NAMES


LOCALIZED_TEMPLATES: dict[SupportedLanguage, dict[str, str]] = {
    "en": {
        "headline": "{app_name} — Indicative Privacy Risk: {score}/100 ({tier})",
        "summary": (
            "Based on the declared privacy policy and {perm_count} requested permissions, {app_name} shows a "
            "{tier} indicative risk profile ({score}/100). {mismatch_note} Remember: this report explains declared "
            "practices, not verified runtime behaviour."
        ),
        "verdict_high": "Exercise caution before granting sensitive permissions or sharing personal data.",
        "verdict_mid": "Review optional data sharing and restrict permissions to 'While using the app'.",
        "verdict_low": "Declared practices appear relatively transparent; still audit unused permissions periodically.",
        "action_summary": "Revoke unnecessary OS permissions, opt out of ad profiling, and use the DPDP erasure template if needed.",
        "tts": (
            "Hello, this is Suraksha Sakhi. For {app_name}, the indicative privacy risk score is {score} out of 100, "
            "which is {tier} risk. {mismatch_note} {verdict} Please check the DPDP Rights tab for step-by-step "
            "permission revocation and data erasure steps."
        ),
    },
    "hi": {
        "headline": "{app_name} — सांकेतिक गोपनीयता जोखिम: {score}/100 ({tier})",
        "summary": (
            "घोषित गोपनीयता नीति और {perm_count} अनुमतियों के आधार पर, {app_name} का सांकेतिक जोखिम स्कोर {score}/100 ({tier}) है। "
            "{mismatch_note} यह रिपोर्ट ऐप की घोषित नीतियों को समझाती है, सत्यापित व्यवहार को नहीं।"
        ),
        "verdict_high": "संवेदनशील अनुमतियाँ देने से पहले सावधानी बरतें और अनावश्यक एक्सेस हटाएँ।",
        "verdict_mid": "वैकल्पिक डेटा साझाकरण बंद करें और अनुमतियों को 'केवल उपयोग के समय' तक सीमित रखें।",
        "verdict_low": "घोषित नीति अपेक्षाकृत पारदर्शी है; फिर भी समय-समय पर अनुमतियाँ जाँचते रहें।",
        "action_summary": "अनावश्यक फ़ोन अनुमतियाँ बंद करें और आवश्यकता होने पर DPDP डेटा हटाने का ईमेल भेजें।",
        "tts": (
            "नमस्ते, मैं सुरक्षा सखी हूँ। {app_name} के लिए सांकेतिक गोपनीयता जोखिम स्कोर 100 में से {score} है। "
            "{mismatch_note} {verdict} कृपया सुरक्षा कदमों के लिए DPDP अधिकार अनुभाग देखें।"
        ),
    },
    "kn": {
        "headline": "{app_name} — ಸೂಚಕ ಗೌಪ್ಯತಾ ಅಪಾಯ: {score}/100 ({tier})",
        "summary": (
            "ಘೋಷಿತ ಗೌಪ್ಯತಾ ನೀತಿ ಮತ್ತು {perm_count} ಅನುಮತಿಗಳ ಆಧಾರದ ಮೇಲೆ, {app_name} ಸೂಚಕ ಅಪಾಯ ಮಟ್ಟ {score}/100 ({tier}) ಆಗಿದೆ. "
            "{mismatch_note} ಈ ವರದಿ ಘೋಷಿತ ನೀತಿಗಳನ್ನು ಮಾತ್ರ ವಿವರಿಸುತ್ತದೆ."
        ),
        "verdict_high": "ಸೂಕ್ಷ್ಮ ಅನುಮತಿಗಳನ್ನು ನೀಡುವ ಮೊದಲು ಎಚ್ಚರ ವಹಿಸಿ ಮತ್ತು ಅನಗತ್ಯ ಪ್ರವೇಶವನ್ನು ರದ್ದುಗೊಳಿಸಿ.",
        "verdict_mid": "ಐಚ್ಛಿಕ ಡೇಟಾ ಹಂಚಿಕೆಯನ್ನು ಆಫ್ ಮಾಡಿ ಮತ್ತು ಅಗತ್ಯವಿರುವ ಅನುಮತಿಗಳನ್ನು ಮಾತ್ರ ನೀಡಿ.",
        "verdict_low": "ಘೋಷಿತ ನೀತಿಗಳು ತುಲನಾತ್ಮಕವಾಗಿ ಸ್ಪಷ್ಟವಾಗಿವೆ; ಆದರೂ ನಿಯಮಿತವಾಗಿ ಅನುಮತಿಗಳನ್ನು ಪರಿಶೀಲಿಸಿ.",
        "action_summary": "ಅನಗತ್ಯ ಫೋನ್ ಅನುಮತಿಗಳನ್ನು ತೆಗೆದುಹಾಕಿ ಮತ್ತು ಅಗತ್ಯವಿದ್ದರೆ DPDP ಡೇಟಾ ಅಳಿಸುವಿಕೆ ವಿನಂತಿ ಕಳುಹಿಸಿ.",
        "tts": (
            "ನಮಸ್ಕಾರ, ನಾನು ಸುರಕ್ಷಾ ಸಖಿ. {app_name} ಆ್ಯಪ್‌ನ ಸೂಚಕ ಗೌಪ್ಯತಾ ಅಪಾಯದ ಅಂಕ 100ಕ್ಕೆ {score} ಆಗಿದೆ. "
            "{mismatch_note} {verdict} ದಯವಿಟ್ಟು DPDP ಹಕ್ಕುಗಳ ವಿಭಾಗದಲ್ಲಿ ಮುಂದಿನ ಕ್ರಮಗಳನ್ನು ನೋಡಿ."
        ),
    },
    "te": {
        "headline": "{app_name} — సూచిక గోప్యతా ప్రమాదం: {score}/100 ({tier})",
        "summary": (
            "ప్రకటించిన గోప్యతా విధానం మరియు {perm_count} అనుమతుల ఆధారంగా, {app_name} సూచిక ప్రమాద స్కోర్ {score}/100 ({tier}). "
            "{mismatch_note} ఈ నివేదిక ప్రకటించిన విధానాలను మాత్రమే వివరిస్తుంది."
        ),
        "verdict_high": "సున్నితమైన అనుమతులు ఇచ్చే ముందు జాగ్రత్త వహించండి మరియు అనవసర అనుమతులను రద్దు చేయండి.",
        "verdict_mid": "ఐచ్ఛిక డేటా భాగస్వామ్యాన్ని ఆపివేసి, అనుమతులను పరిమితం చేయండి.",
        "verdict_low": "ప్రకటించిన విధానాలు స్పష్టంగా ఉన్నాయి; అయినా అనుమతులను ఎప్పటికప్పుడు తనిఖీ చేయండి.",
        "action_summary": "అవసరం లేని అనుమతులను ఆపివేసి, అవసరమైతే DPDP డేటా తొలగింపు అభ్యర్థన పంపండి.",
        "tts": (
            "నమస్కారం, నేను సురక్షా సఖి. {app_name} కోసం సూచిక గోప్యతా ప్రమాద స్కోర్ 100కి {score}. "
            "{mismatch_note} {verdict} దయచేసి DPDP హక్కుల విభాగాన్ని చూడండి."
        ),
    },
    "ta": {
        "headline": "{app_name} — குறிப்பு தனியுரிமை ஆபத்து: {score}/100 ({tier})",
        "summary": (
            "அறிவிக்கப்பட்ட தனியுரிமைக் கொள்கை மற்றும் {perm_count} அனுமதிகளின் அடிப்படையில், {app_name} இன் குறிப்பு ஆபத்து மதிப்பெண் "
            "{score}/100 ({tier}). {mismatch_note} இது அறிவிக்கப்பட்ட நடைமுறைகளை மட்டுமே விளக்குகிறது."
        ),
        "verdict_high": "முக்கியமான அனுமதிகளை வழங்கும் முன் கவனமாக இருங்கள்; தேவையற்ற அணுகலை நீக்கவும்.",
        "verdict_mid": "விருப்பத் தரவுப் பகிர்வை முடக்கி, பயன்படுத்தும்போது மட்டும் அனுமதியைத் தேர்ந்தெடுக்கவும்.",
        "verdict_low": "அறிவிக்கப்பட்ட நடைமுறைகள் தெளிவாக உள்ளன; இருப்பினும் அனுமதிகளை அவ்வப்போது சரிபார்க்கவும்.",
        "action_summary": "தேவையற்ற அனுமதிகளை ரத்து செய்து, தேவைப்பட்டால் DPDP தரவு நீக்கக் கோரிக்கையை அனுப்பவும்.",
        "tts": (
            "வணக்கம், நான் சுரக்ஷா சகி. {app_name} செயலிக்கான குறிப்பு தனியுரிமை ஆபத்து மதிப்பெண் 100க்கு {score}. "
            "{mismatch_note} {verdict} விவரங்களுக்கு DPDP உரிமைகள் பகுதியைப் பார்க்கவும்."
        ),
    },
    "ml": {
        "headline": "{app_name} — സൂചക സ്വകാര്യതാ അപകടസാധ്യത: {score}/100 ({tier})",
        "summary": (
            "പ്രഖ്യാപിത സ്വകാര്യതാ നയവും {perm_count} അനുമതികളും അടിസ്ഥാനമാക്കി, {app_name}-ന്റെ സൂചക അപകടസാധ്യത "
            "{score}/100 ({tier}) ആണ്. {mismatch_note} ഈ റിപ്പോർട്ട് പ്രഖ്യാപിത നയങ്ങൾ മാത്രമാണ് വിശദീകരിക്കുന്നത്."
        ),
        "verdict_high": "പ്രധാന അനുമതികൾ നൽകുന്നതിന് മുമ്പ് ജാഗ്രത പാലിക്കുകയും അനാവശ്യ ആക്‌സസ് പിൻവലിക്കുകയും ചെയ്യുക.",
        "verdict_mid": "ഐച്ഛിക ഡാറ്റാ പങ്കിടൽ ഓഫ് ചെയ്ത് അനുമതികൾ പരിമിതപ്പെടുത്തുക.",
        "verdict_low": "പ്രഖ്യാപിത നയങ്ങൾ വ്യക്തമാണ്; എങ്കിലും അനുമതികൾ ഇടയ്ക്കിടെ പരിശോധിക്കുക.",
        "action_summary": "അനാവശ്യ അനുമതികൾ നീക്കം ചെയ്ത് ആവശ്യമെങ്കിൽ DPDP ഡാറ്റാ മായ്ക്കൽ അഭ്യർത്ഥന അയയ്ക്കുക.",
        "tts": (
            "നമസ്കാരം, ഞാൻ സുരക്ഷാ സഖി ആണ്. {app_name}-നുള്ള സൂചക സ്വകാര്യതാ അപകടസാധ്യത 100-ൽ {score} ആണ്. "
            "{mismatch_note} {verdict} തുടർനടപടികൾക്കായി DPDP അവകാശങ്ങൾ കാണുക."
        ),
    },
}


def build_localized_fallback(
    language: SupportedLanguage,
    app_name: str,
    score: int,
    tier: str,
    permissions: list[PermissionMismatch],
    findings: list[EvidenceFinding],
) -> LocalizedContent:
    """Create localized summary and TTS script when Gemini is not configured."""
    tpl = LOCALIZED_TEMPLATES.get(language, LOCALIZED_TEMPLATES["en"])
    mismatches = [p for p in permissions if p.status in ("mismatch", "excessive")]
    if mismatches:
        mismatch_note = f"{len(mismatches)} permission-purpose mismatch(es) flagged ({', '.join(m.label for m in mismatches[:2])})."
    else:
        mismatch_note = "No major permission-purpose mismatches were flagged."

    if score >= 55:
        verdict = tpl["verdict_high"]
    elif score >= 32:
        verdict = tpl["verdict_mid"]
    else:
        verdict = tpl["verdict_low"]

    fmt_args = {
        "app_name": app_name,
        "score": score,
        "tier": tier,
        "perm_count": len(permissions),
        "mismatch_note": mismatch_note,
        "verdict": verdict,
    }

    return LocalizedContent(
        language=language,
        language_name=LANGUAGE_NAMES[language],
        headline=tpl["headline"].format(**fmt_args),
        executive_summary=tpl["summary"].format(**fmt_args),
        risk_verdict=verdict,
        key_concerns=[f.title for f in findings[:4]],
        action_summary=tpl["action_summary"],
        tts_script=tpl["tts"].format(**fmt_args),
    )


def answer_question_fallback(req: AssistantQuestionRequest) -> AssistantResponse:
    """Deterministic contextual Q&A fallback for report questions and In-App Assistant."""
    q = req.question.lower()
    report = req.report

    if report is not None:
        cited: list[str] = []
        if any(w in q for w in ("permission", "location", "contact", "camera", "sms", "mic", "safe to allow", "grant")):
            flagged = [p for p in report.permission_analysis if p.status != "justified"]
            if flagged:
                items = "; ".join(f"{p.label} ({p.status}: {p.reason})" for p in flagged[:3])
                cited = [p.policy_evidence_quote for p in flagged if p.policy_evidence_quote][:2]
                answer = (
                    f"For {report.app_name}, these permissions need caution: {items}. "
                    f"You can revoke them under Android Settings > Apps > {report.app_name} > Permissions."
                )
            else:
                answer = (
                    f"The listed permissions for {report.app_name} align with its '{report.app_category}' category, "
                    f"though you should still choose 'Only while using the app' where possible."
                )
            return AssistantResponse(
                answer=answer,
                cited_evidence=cited,
                suggested_followups=[
                    "How do I withdraw consent or delete my data?",
                    "Who does this app share data with?",
                    "Are there more transparent alternatives?",
                ],
                engine_mode="nlp_rules_fallback",
            )

        if any(w in q for w in ("share", "third", "sell", "broker", "ad", "partner")):
            tps = report.extracted_info.third_party_sharing
            sharing_findings = [f for f in report.findings if "Sharing" in f.category or "Collection" in f.category]
            cited = [f.policy_quote for f in sharing_findings if f.policy_quote][:2]
            if tps:
                answer = (
                    f"{report.app_name}'s declared policy references sharing with: {', '.join(tps)}. "
                    + (sharing_findings[0].summary if sharing_findings else "")
                )
            else:
                answer = f"No external ad-broker sharing was detected in {report.app_name}'s declared policy excerpt."
            return AssistantResponse(
                answer=answer,
                cited_evidence=cited,
                suggested_followups=[
                    "How long do they keep my data?",
                    "Draft a DPDP erasure request for me.",
                ],
                engine_mode="nlp_rules_fallback",
            )

        if any(w in q for w in ("delete", "erasure", "withdraw", "dpdp", "right", "grievance", "retain", "long")):
            ret = "; ".join(report.extracted_info.retention_periods[:2])
            answer = (
                f"Retention declared: {ret}. Under the DPDP Act 2023 (Sections 6(4) & 12), you can withdraw consent "
                f"and demand erasure by emailing {report.dpdp_actions.grievance_officer_contact}. "
                f"A ready-to-send email draft is available in the DPDP Rights tab."
            )
            return AssistantResponse(
                answer=answer,
                cited_evidence=report.extracted_info.retention_periods[:1],
                suggested_followups=[
                    "Which permissions should I revoke right now?",
                    "Show me alternative apps.",
                ],
                engine_mode="nlp_rules_fallback",
            )

        if any(w in q for w in ("alternative", "better", "instead", "replace")):
            if report.alternatives:
                alts = "; ".join(f"{a.name} (indicative score {a.indicative_score}/100)" for a in report.alternatives[:3])
                answer = (
                    f"Comparatively more transparent options in {report.app_category}: {alts}. "
                    f"Note: no app is claimed to be completely safe; scores compare declared practices."
                )
            else:
                answer = "Consider using browser-based access or minimal open-source utilities without ad SDKs."
            return AssistantResponse(
                answer=answer,
                suggested_followups=["What are the highest risks in this app?"],
                engine_mode="nlp_rules_fallback",
            )

        top_findings = "; ".join(f"{f.title} ({f.severity})" for f in report.findings[:3])
        return AssistantResponse(
            answer=(
                f"{report.app_name} has an indicative risk score of {report.indicative_risk_score}/100 ({report.risk_tier}). "
                f"Key findings: {top_findings}. Note that this reflects declared policies, not verified runtime behaviour."
            ),
            cited_evidence=[f.policy_quote for f in report.findings if f.policy_quote][:2],
            suggested_followups=[
                "Which permissions are mismatched?",
                "Who receives my data?",
                "How do I request data erasure?",
            ],
            engine_mode="nlp_rules_fallback",
        )

    # In-App Floating Assistant quick contextual answer (before full report)
    app_label = req.context_app_name or "this app"
    perms_text = ", ".join(req.permissions) if req.permissions else "sensitive permissions"
    if any(w in q for w in ("contact", "sms", "location", "torch", "flashlight", "why", "allow", "safe")):
        answer = (
            f"Quick Sakhi Check for {app_label}: Be cautious before tapping 'Allow' on {perms_text}. "
            f"Check whether the permission is strictly needed for the action you are performing right now. "
            f"Choose 'While using the app' or 'Ask every time', or open a full Suraksha Sakhi analysis to inspect the privacy policy."
        )
    else:
        answer = (
            f"Suraksha Sakhi In-App Companion (user-initiated, zero background monitoring): "
            f"I can help check {app_label}'s permissions ({perms_text}) or explain a privacy clause you paste here. "
            f"For evidence-backed risk scoring and DPDP erasure drafts, launch the full analysis."
        )

    return AssistantResponse(
        answer=answer,
        suggested_followups=[
            f"Is it safe to allow {perms_text}?",
            "Open full analysis for this app",
        ],
        engine_mode="nlp_rules_fallback",
        link_to_full_analysis_recommended=True,
    )
