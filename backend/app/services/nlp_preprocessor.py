"""NLP preprocessing: text cleaning, sentence segmentation, entity & clause extraction.

Uses spaCy automatically if available with a loaded model, and falls back seamlessly
to deterministic Python linguistic rules so preprocessing always runs reliably.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from ..schemas import ExtractedPolicyInfo

try:
    import spacy  # type: ignore

    _SPACY_AVAILABLE = True
except Exception:
    spacy = None
    _SPACY_AVAILABLE = False


DATA_CATEGORY_PATTERNS: dict[str, tuple[str, ...]] = {
    "Precise Location / GPS": ("precise location", "gps", "geolocation", "latitude", "longitude", "background location"),
    "Contacts / Phonebook": ("contact list", "contacts list", "phonebook", "address book", "contact graph"),
    "SMS / OTP Messages": ("sms", "text messages", "otp", "one-time password"),
    "Call Logs / Metadata": ("call log", "call history", "call metadata"),
    "Device Identifiers (IMEI/Ad ID)": ("imei", "device identifier", "advertising id", "gaid", "idfa", "mac address", "ip address"),
    "Financial & KYC Records": ("bank", "upi", "kyc", "transaction history", "pan", "aadhaar", "credit"),
    "Camera / Photos / Media": ("camera", "photos", "images", "media", "gallery"),
    "Microphone / Audio": ("microphone", "audio", "voice", "recording"),
    "Health & Biometric Sensors": ("heart rate", "sleep", "biometric", "health", "body sensor", "step count"),
    "App Inventory & Usage Behaviour": ("installed app", "app inventory", "usage", "browsing", "behavioural", "behavioral"),
}

PURPOSE_PATTERNS: dict[str, tuple[str, ...]] = {
    "Core App Functionality": ("operate", "provide", "fulfill", "deliver", "payment", "settlement", "qr scanning", "wellness dashboard"),
    "Targeted / Behavioural Advertising": ("advertising", "targeted", "ad campaign", "behavioural", "behavioral", "promotional offer", "cross-sell", "marketing"),
    "Analytics & Profiling": ("analytics", "profiling", "attribution", "credit scoring", "improve", "recommendation"),
    "Fraud Prevention & Regulatory Compliance": ("fraud", "rbi", "npci", "regulatory", "compliance", "security", "audit"),
}

THIRD_PARTY_PATTERNS: tuple[tuple[str, str], ...] = (
    ("data broker", "Data Brokers"),
    ("advertising network", "Advertising Networks"),
    ("ad network", "Advertising Networks"),
    ("ad-tech", "Ad-Tech Partners"),
    ("meta pixel", "Meta Pixel"),
    ("google analytics", "Google Analytics"),
    ("analytics sdk", "Third-Party Analytics SDKs"),
    ("adpulse", "AdPulse SDK"),
    ("tracksphere", "TrackSphere SDK"),
    ("marketing", "Marketing Affiliates"),
    ("lending partner", "Lending / Credit Partners"),
    ("credit-bureau", "Credit Bureaus"),
    ("npci", "NPCI / Payment Rails"),
    ("partner bank", "Partner Banks"),
    ("restaurant", "Partner Restaurants & Delivery Fleets"),
    ("cloud infrastructure", "Cloud Infrastructure Providers"),
)

RIGHTS_PATTERNS: dict[str, tuple[str, ...]] = {
    "Consent Withdrawal": ("withdraw consent", "opt out", "opt-out", "revoke consent"),
    "Data Erasure / Deletion": ("erasure", "delete", "deletion", "erase"),
    "Data Access / Export": ("export", "access your", "copy of your"),
    "Correction / Rectification": ("correct", "rectif", "update your personal"),
    "Grievance Redressal": ("grievance officer", "data protection officer", "dpo"),
}


@dataclass
class PreprocessedPolicy:
    cleaned_text: str
    sentences: list[str]
    extracted_info: ExtractedPolicyInfo


def _split_sentences(text: str) -> list[str]:
    if _SPACY_AVAILABLE:
        try:
            nlp = spacy.blank("en")
            nlp.add_pipe("sentencizer")
            doc = nlp(text[:100000])
            sents = [s.text.strip() for s in doc.sents if len(s.text.strip()) > 12]
            if sents:
                return sents
        except Exception:
            pass

    raw = re.split(r"(?<=[.!?])\s+|\n+", text)
    return [s.strip() for s in raw if len(s.strip()) > 12]


def _estimate_readability(text: str, sentences: list[str]) -> str:
    words = re.findall(r"[A-Za-z0-9]+", text)
    if not words or not sentences:
        return "Moderate"
    avg_sentence_len = len(words) / max(len(sentences), 1)
    long_words = sum(1 for w in words if len(w) >= 8)
    long_ratio = long_words / max(len(words), 1)
    if avg_sentence_len >= 24 or long_ratio >= 0.28:
        return "Dense / Legalistic (Hard to Read)"
    if avg_sentence_len >= 16 or long_ratio >= 0.18:
        return "Moderate Complexity"
    return "Clear & Accessible"


def preprocess_policy(policy_text: str) -> PreprocessedPolicy:
    """Clean policy text, segment clauses, and extract structured privacy signals."""
    cleaned = re.sub(r"\r\n?", "\n", policy_text)
    cleaned = re.sub(r"[ \t]+", " ", cleaned)
    cleaned = re.sub(r"\n{3,}", "\n\n", cleaned).strip()

    sentences = _split_sentences(cleaned)
    lower = cleaned.lower()
    words = re.findall(r"[A-Za-z0-9]+", cleaned)

    data_collected = [
        label
        for label, keywords in DATA_CATEGORY_PATTERNS.items()
        if any(kw in lower for kw in keywords)
    ]

    declared_purposes = [
        label
        for label, keywords in PURPOSE_PATTERNS.items()
        if any(kw in lower for kw in keywords)
    ]

    third_party_sharing: list[str] = []
    for kw, label in THIRD_PARTY_PATTERNS:
        if kw in lower and label not in third_party_sharing:
            third_party_sharing.append(label)

    # Retention period extraction
    retention_periods: list[str] = []
    for sent in sentences:
        s_low = sent.lower()
        if any(k in s_low for k in ("retain", "retention", "stored for", "store", "indefinitely", "years", "hours", "months")):
            if any(k in s_low for k in ("retain", "retention", "indefinitely", "years", "hours", "months", "active")):
                retention_periods.append(sent[:220])
    if not retention_periods:
        retention_periods.append("No explicit retention duration stated in policy excerpt.")

    user_rights = [
        label
        for label, keywords in RIGHTS_PATTERNS.items()
        if any(kw in lower for kw in keywords)
    ]

    emails = re.findall(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", cleaned)
    grievance_contacts = list(dict.fromkeys(emails))

    # Key informative clauses
    key_clauses: list[str] = []
    clause_signals = (
        "sell", "share", "third-party", "third party", "retain", "indefinitely",
        "withdraw", "erasure", "delete", "grievance", "background", "advertising",
        "broker", "consent", "contacts", "location", "sms", "call log",
    )
    for sent in sentences:
        if any(sig in sent.lower() for sig in clause_signals):
            key_clauses.append(sent[:260])
        if len(key_clauses) >= 8:
            break

    info = ExtractedPolicyInfo(
        word_count=len(words),
        sentence_count=len(sentences),
        readability_grade=_estimate_readability(cleaned, sentences),
        data_collected=data_collected,
        declared_purposes=declared_purposes,
        third_party_sharing=third_party_sharing,
        retention_periods=retention_periods[:4],
        user_rights_mentioned=user_rights,
        grievance_contacts=grievance_contacts,
        key_clauses=key_clauses,
    )

    return PreprocessedPolicy(cleaned_text=cleaned, sentences=sentences, extracted_info=info)
