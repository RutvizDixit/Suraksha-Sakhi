from __future__ import annotations

from typing import Literal, Optional
from pydantic import BaseModel, Field


SupportedLanguage = Literal["en", "hi", "kn", "te", "ta", "ml"]
EntryPoint = Literal["standalone", "share_to_sakhi", "in_app_assistant"]
Severity = Literal["high", "medium", "low", "info"]
PermissionStatus = Literal["justified", "unclear", "mismatch", "excessive"]


class AnalysisRequest(BaseModel):
    app_name: str = Field(..., min_length=1, max_length=120, description="Name of the mobile application")
    app_category: str = Field(default="General Utility", description="Application category for permission-purpose checks")
    app_url: Optional[str] = Field(default=None, description="Optional store or privacy policy URL")
    permissions: list[str] = Field(default_factory=list, description="List of requested permissions")
    policy_text: str = Field(..., min_length=20, description="Raw privacy policy text or extracted document text")
    language: SupportedLanguage = Field(default="en", description="Report output language")
    entry_point: EntryPoint = Field(default="standalone", description="Which Suraksha Sakhi surface initiated the request")
    user_email: Optional[str] = Field(default="[Your Email]", description="Optional user email for DPDP erasure draft")
    user_name: Optional[str] = Field(default="[Your Full Name]", description="Optional user name for DPDP erasure draft")


class ExtractedPolicyInfo(BaseModel):
    word_count: int
    sentence_count: int
    readability_grade: str
    data_collected: list[str] = Field(default_factory=list)
    declared_purposes: list[str] = Field(default_factory=list)
    third_party_sharing: list[str] = Field(default_factory=list)
    retention_periods: list[str] = Field(default_factory=list)
    user_rights_mentioned: list[str] = Field(default_factory=list)
    grievance_contacts: list[str] = Field(default_factory=list)
    key_clauses: list[str] = Field(default_factory=list)


class PermissionMismatch(BaseModel):
    permission: str
    label: str
    risk_level: Severity
    status: PermissionStatus
    reason: str
    policy_evidence_quote: Optional[str] = None
    revocation_tip: str


class EvidenceFinding(BaseModel):
    id: str
    title: str
    category: str
    severity: Severity
    summary: str
    policy_quote: Optional[str] = None
    recommendation: str


class ScoreBreakdown(BaseModel):
    permission_risk: int = Field(ge=0, le=100)
    data_sharing_risk: int = Field(ge=0, le=100)
    retention_transparency_risk: int = Field(ge=0, le=100)
    dpdp_readiness_risk: int = Field(ge=0, le=100)


class DataFlowNode(BaseModel):
    id: str
    label: str
    node_type: Literal["app", "permission", "data", "purpose", "third_party", "retention"]
    risk_level: Severity = "info"
    detail: str = ""


class DataFlowEdge(BaseModel):
    id: str
    source: str
    target: str
    label: str
    animated: bool = False


class DataSharingGraph(BaseModel):
    nodes: list[DataFlowNode]
    edges: list[DataFlowEdge]


class DpdpActionItem(BaseModel):
    grievance_officer_contact: str
    dpdp_sections_applicable: list[str]
    permission_revocation_steps: list[str]
    consent_withdrawal_steps: list[str]
    data_erasure_email_subject: str
    data_erasure_email_body: str


class AlternativeApp(BaseModel):
    name: str
    category: str
    indicative_score: int
    highlights: list[str]
    comparison_note: str
    disclaimer: str = "Comparative observation based on declared privacy practices; no app is guaranteed completely safe."


class LocalizedContent(BaseModel):
    language: SupportedLanguage
    language_name: str
    headline: str
    executive_summary: str
    risk_verdict: str
    key_concerns: list[str]
    action_summary: str
    tts_script: str


class PrivacyReport(BaseModel):
    report_id: str
    app_name: str
    app_category: str
    entry_point: EntryPoint
    engine_mode: Literal["gemini_plus_rules", "nlp_rules_fallback"]
    gemini_model_used: Optional[str] = None
    indicative_risk_score: int = Field(ge=0, le=100)
    risk_tier: Literal["Low", "Moderate", "High", "Critical"]
    disclaimer: str = (
        "Reports explain declared privacy practices, not verified app behaviour. "
        "Risk scores are indicative and do not constitute legal advice."
    )
    score_breakdown: ScoreBreakdown
    extracted_info: ExtractedPolicyInfo
    permission_analysis: list[PermissionMismatch]
    findings: list[EvidenceFinding]
    data_sharing_graph: DataSharingGraph
    dpdp_actions: DpdpActionItem
    alternatives: list[AlternativeApp]
    localized: LocalizedContent


class AssistantQuestionRequest(BaseModel):
    question: str = Field(..., min_length=2, max_length=600)
    language: SupportedLanguage = "en"
    report: Optional[PrivacyReport] = None
    context_app_name: Optional[str] = None
    context_snippet: Optional[str] = None
    permissions: list[str] = Field(default_factory=list)


class AssistantResponse(BaseModel):
    answer: str
    cited_evidence: list[str] = Field(default_factory=list)
    suggested_followups: list[str] = Field(default_factory=list)
    engine_mode: Literal["gemini_plus_rules", "nlp_rules_fallback"]
    link_to_full_analysis_recommended: bool = False


class ShareResolveRequest(BaseModel):
    shared_text_or_url: str = Field(..., min_length=3, max_length=25000)
    app_name_hint: Optional[str] = None


class ShareResolveResponse(BaseModel):
    detected_type: Literal["play_store_live", "url", "policy_excerpt"]
    app_name: str
    app_category: str
    permissions: list[str]
    policy_text: str
    source_note: str
    policy_url: Optional[str] = None
    developer_email: Optional[str] = None


class PdfExtractResponse(BaseModel):
    filename: str
    page_count: int
    extraction_engine: str
    char_count: int
    cleaned_text: str
    sections_detected: list[str]


class ManifestExtractResponse(BaseModel):
    filename: str
    package_name: Optional[str] = None
    raw_permissions_found: list[str]
    mapped_permissions: list[str]


GrievanceStatus = Literal["Drafted", "Sent", "Awaiting Response", "Resolved", "Escalated"]


class GrievanceCreateRequest(BaseModel):
    report_id: Optional[str] = None
    app_name: str = Field(..., min_length=1, max_length=120)
    grievance_contact: str = Field(..., min_length=3, max_length=180)
    user_name: str = Field(default="Citizen User", max_length=120)
    user_email: str = Field(default="citizen@example.in", max_length=120)
    subject: str = Field(..., min_length=3, max_length=250)
    body: str = Field(..., min_length=10)
    status: GrievanceStatus = "Drafted"
    notes: str = ""


class GrievanceUpdateRequest(BaseModel):
    status: Optional[GrievanceStatus] = None
    notes: Optional[str] = None


class GrievanceRecord(BaseModel):
    grievance_id: str
    report_id: Optional[str] = None
    created_at: str
    updated_at: str
    app_name: str
    grievance_contact: str
    user_name: str
    user_email: str
    subject: str
    body: str
    status: GrievanceStatus
    notes: str

