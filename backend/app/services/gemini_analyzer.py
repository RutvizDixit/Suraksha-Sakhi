"""Google Gemini API integration for policy reasoning, tailored alternatives, localization, and Q&A."""

from __future__ import annotations

import os
import sys
from typing import Optional

from pydantic import BaseModel, Field

from ..schemas import (
    AlternativeApp,
    AnalysisRequest,
    AssistantQuestionRequest,
    EvidenceFinding,
    LocalizedContent,
    SupportedLanguage,
)
from .nlp_preprocessor import PreprocessedPolicy

try:
    from google import genai
    from google.genai import types

    _GENAI_IMPORTED = True
except Exception:
    genai = None  # type: ignore
    types = None  # type: ignore
    _GENAI_IMPORTED = False


LANGUAGE_NAMES: dict[SupportedLanguage, str] = {
    "en": "English",
    "hi": "Hindi (हिन्दी)",
    "kn": "Kannada (ಕನ್ನಡ)",
    "te": "Telugu (తెలుగు)",
    "ta": "Tamil (தமிழ்)",
    "ml": "Malayalam (മലയാളം)",
}


class GeminiFindingItem(BaseModel):
    title: str = Field(description="Concise finding title")
    category: str = Field(description="Category: Permission Analysis, Data Sharing, Retention, or DPDP Rights")
    severity: str = Field(description="One of: high, medium, low, info")
    summary: str = Field(description="Plain-language explanation grounded in declared policy")
    policy_quote: Optional[str] = Field(default=None, description="Short verbatim quote from the provided policy")
    recommendation: str = Field(description="Actionable user step")


class GeminiAlternativeItem(BaseModel):
    name: str = Field(description="Real, well-known privacy-respecting alternative app or approach")
    indicative_score: int = Field(ge=5, le=90, description="Indicative risk score (lower is lower risk)")
    highlights: list[str] = Field(description="2-3 concise reasons it is comparatively more transparent")
    comparison_note: str = Field(description="Brief comparison against the audited app")


class GeminiAnalysisOutput(BaseModel):
    additional_findings: list[GeminiFindingItem] = Field(default_factory=list)
    recommended_alternatives: list[GeminiAlternativeItem] = Field(
        description="2 to 3 real, comparatively more transparent alternative apps for this category"
    )
    localized_headline: str
    localized_executive_summary: str
    localized_risk_verdict: str
    localized_key_concerns: list[str]
    localized_action_summary: str
    localized_tts_script: str


class GeminiQaOutput(BaseModel):
    answer: str
    cited_evidence: list[str] = Field(default_factory=list)
    suggested_followups: list[str] = Field(default_factory=list)


def _get_client(api_key_override: Optional[str] = None):
    if not _GENAI_IMPORTED:
        return None
    key = (api_key_override or os.getenv("GEMINI_API_KEY") or "").strip()
    if not key:
        return None
    return genai.Client(api_key=key)


def _get_model_name() -> str:
    return (os.getenv("GEMINI_MODEL") or "gemini-3.1-flash-lite").strip()


def run_gemini_enrichment(
    request: AnalysisRequest,
    preprocessed: PreprocessedPolicy,
    rule_findings: list[EvidenceFinding],
    indicative_score: int,
    risk_tier: str,
    api_key_override: Optional[str] = None,
) -> tuple[Optional[GeminiAnalysisOutput], Optional[str]]:
    """Call Gemini for deeper policy reasoning, tailored alternatives, and native localization."""
    client = _get_client(api_key_override)
    if client is None:
        return None, None

    model_name = _get_model_name()
    target_lang = LANGUAGE_NAMES.get(request.language, "English")
    rule_summary = "\n".join(f"- [{f.severity}] {f.title}: {f.summary}" for f in rule_findings)

    prompt = (
        f"You are Suraksha Sakhi, an explainable digital consent & India DPDP Act 2023 privacy auditor.\n"
        f"Important constraints:\n"
        f"- Explain ONLY declared privacy practices from the supplied text; do NOT claim verified runtime app behaviour.\n"
        f"- Keep scores indicative ({indicative_score}/100, tier: {risk_tier}).\n"
        f"- Keep every text field concise (1-2 sentences).\n"
        f"- Ground any `additional_findings` with verbatim quotes from the policy text.\n"
        f"- You MUST populate `recommended_alternatives` with 2 to 3 real, well-known, comparatively more transparent alternatives specifically suited for '{request.app_name}' ({request.app_category}). Never claim any alternative is completely safe.\n"
        f"- Write all `localized_*` fields in {target_lang} using clear, everyday language for ordinary smartphone users.\n"
        f"- The `localized_tts_script` should be 3-4 warm, spoken-friendly sentences suitable for text-to-speech playback.\n\n"
        f"App Name: {request.app_name}\n"
        f"App Category: {request.app_category}\n"
        f"Requested Permissions: {', '.join(request.permissions) or 'None specified'}\n"
        f"Rule-Based Findings Already Identified:\n{rule_summary}\n\n"
        f"Privacy Policy Text:\n{preprocessed.cleaned_text[:12000]}"
    )

    try:
        response = client.models.generate_content(
            model=model_name,
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                response_schema=GeminiAnalysisOutput,
                temperature=0.2,
            ),
        )
        raw_text = (response.text or "").strip()
        if not raw_text:
            return None, None
        parsed = GeminiAnalysisOutput.model_validate_json(raw_text)
        return parsed, model_name
    except Exception as exc:
        print(f"[Suraksha Sakhi] Gemini enrichment error ({model_name}): {exc}", file=sys.stderr)
        return None, None


def convert_gemini_alternatives(
    gemini_out: GeminiAnalysisOutput,
    app_category: str,
    current_app_name: str,
) -> list[AlternativeApp]:
    """Convert Gemini-suggested alternatives into AlternativeApp objects with mandatory disclaimers."""
    items: list[AlternativeApp] = []
    for alt in gemini_out.recommended_alternatives[:3]:
        if alt.name.strip().lower() == current_app_name.strip().lower():
            continue
        items.append(
            AlternativeApp(
                name=alt.name.strip(),
                category=app_category,
                indicative_score=max(5, min(90, alt.indicative_score)),
                highlights=alt.highlights[:4] or ["Comparatively lighter permission and data-sharing footprint"],
                comparison_note=alt.comparison_note.strip(),
            )
        )
    return items


def run_gemini_qa(
    req: AssistantQuestionRequest,
    api_key_override: Optional[str] = None,
) -> Optional[GeminiQaOutput]:
    """Answer user privacy questions contextually using Gemini."""
    client = _get_client(api_key_override)
    if client is None:
        return None

    model_name = _get_model_name()
    target_lang = LANGUAGE_NAMES.get(req.language, "English")

    context_parts: list[str] = []
    if req.report:
        context_parts.append(
            f"Analyzed App: {req.report.app_name} ({req.report.app_category})\n"
            f"Indicative Risk Score: {req.report.indicative_risk_score}/100 ({req.report.risk_tier})\n"
            f"Permissions: {', '.join(p.label + ' [' + p.status + ']' for p in req.report.permission_analysis)}\n"
            f"Findings:\n"
            + "\n".join(
                f"- {f.title} ({f.severity}): {f.summary} | Quote: {f.policy_quote or 'N/A'}"
                for f in req.report.findings
            )
            + f"\nRetention: {'; '.join(req.report.extracted_info.retention_periods)}\n"
            + f"Third Parties: {', '.join(req.report.extracted_info.third_party_sharing) or 'None listed'}\n"
            + f"Grievance Contact: {req.report.dpdp_actions.grievance_officer_contact}"
        )
    if req.context_app_name or req.context_snippet or req.permissions:
        context_parts.append(
            f"Consent Companion Context:\nApp: {req.context_app_name or 'Not specified'}\n"
            f"Permissions in question: {', '.join(req.permissions) or 'None specified'}\n"
            f"Policy Snippet: {req.context_snippet or 'None provided'}"
        )

    prompt = (
        f"You are Suraksha Sakhi, a friendly user-initiated privacy companion & DPDP Act 2023 assistant.\n"
        f"Answer the user's question in {target_lang} concisely and clearly for ordinary smartphone users.\n"
        f"Cite verbatim quotes in `cited_evidence` when available in the context, and suggest 2-3 short follow-up questions.\n"
        f"Never claim verified hidden runtime app behaviour; distinguish declared policy vs. permission risks.\n\n"
        f"Context:\n{chr(10).join(context_parts) or 'General privacy & DPDP Act 2023 guidance.'}\n\n"
        f"User Question: {req.question}"
    )

    try:
        response = client.models.generate_content(
            model=model_name,
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                response_schema=GeminiQaOutput,
                temperature=0.3,
            ),
        )
        raw_text = (response.text or "").strip()
        if not raw_text:
            return None
        return GeminiQaOutput.model_validate_json(raw_text)
    except Exception as exc:
        print(f"[Suraksha Sakhi] Gemini Q&A error ({model_name}): {exc}", file=sys.stderr)
        return None
