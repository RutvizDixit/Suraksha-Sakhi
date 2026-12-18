"""Official Citizen Privacy Audit & DPDP Act 2023 Notice PDF Exporter using fpdf2."""

from __future__ import annotations

from datetime import datetime, timezone
from fpdf import FPDF
from fpdf.enums import XPos, YPos

from ..schemas import PrivacyReport


def _ascii_safe(text: str) -> str:
    """Sanitize Unicode punctuation/non-Latin characters for standard built-in Helvetica PDF fonts."""
    replacements = {
        "\u2014": "-",
        "\u2013": "-",
        "\u2018": "'",
        "\u2019": "'",
        "\u201c": '"',
        "\u201d": '"',
        "\u2022": "*",
        "\u2192": "->",
    }
    for k, v in replacements.items():
        text = text.replace(k, v)
    return text.encode("latin-1", errors="replace").decode("latin-1")


class _CivicAuditPdf(FPDF):
    def header(self):
        # Civic top accent bar (Saffron / Navy / India Green motif)
        self.set_fill_color(255, 153, 51)
        self.rect(0, 0, 70, 2.2, "F")
        self.set_fill_color(11, 36, 71)
        self.rect(70, 0, 70, 2.2, "F")
        self.set_fill_color(19, 136, 8)
        self.rect(140, 0, 70, 2.2, "F")

        self.set_xy(self.l_margin, 7)
        self.set_font("Helvetica", "B", 11)
        self.set_text_color(11, 36, 71)
        self.cell(
            self.epw,
            6,
            "SURAKSHA SAKHI - CITIZEN DIGITAL PRIVACY & DPDP AUDIT REPORT",
            new_x=XPos.LMARGIN,
            new_y=YPos.NEXT,
        )
        self.set_draw_color(209, 217, 230)
        self.line(10, 15, 200, 15)
        self.ln(5)

    def footer(self):
        self.set_y(-14)
        self.set_font("Helvetica", "I", 8)
        self.set_text_color(100, 116, 139)
        self.cell(
            self.epw,
            8,
            f"Suraksha Sakhi DPDP Privacy Risk Auditor | Indicative Declaration Analysis | Page {self.page_no()}",
            align="C",
        )


def _write_block(pdf: _CivicAuditPdf, text: str, h: float = 5.0, border: int = 0, fill: bool = False) -> None:
    pdf.set_x(pdf.l_margin)
    pdf.multi_cell(
        pdf.epw,
        h,
        _ascii_safe(text),
        border=border,
        fill=fill,
        new_x=XPos.LMARGIN,
        new_y=YPos.NEXT,
    )


def generate_audit_pdf_bytes(report: PrivacyReport) -> bytes:
    """Render an official downloadable PDF summary of the PrivacyReport + DPDP Notice."""
    pdf = _CivicAuditPdf()
    pdf.set_margins(12, 20, 12)
    pdf.set_auto_page_break(auto=True, margin=18)
    pdf.add_page()

    # Metadata summary box
    pdf.set_fill_color(245, 247, 250)
    pdf.set_draw_color(209, 217, 230)
    pdf.rect(12, 19, pdf.epw, 28, "DF")
    pdf.set_xy(15, 21)
    pdf.set_font("Helvetica", "B", 13)
    pdf.set_text_color(11, 36, 71)
    pdf.cell(
        pdf.epw - 6,
        7,
        _ascii_safe(f"Application Audited: {report.app_name} ({report.app_category})"),
        new_x=XPos.LMARGIN,
        new_y=YPos.NEXT,
    )

    pdf.set_x(15)
    pdf.set_font("Helvetica", "", 9.5)
    pdf.set_text_color(51, 65, 85)
    ts = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    pdf.cell(
        pdf.epw - 6,
        5.5,
        _ascii_safe(
            f"Report ID: {report.report_id}   |   Generated: {ts}   |   Entry Point: {report.entry_point}"
        ),
        new_x=XPos.LMARGIN,
        new_y=YPos.NEXT,
    )
    pdf.set_x(15)
    pdf.set_font("Helvetica", "B", 10)
    pdf.cell(
        pdf.epw - 6,
        6,
        _ascii_safe(
            f"Indicative Risk Score: {report.indicative_risk_score}/100 ({report.risk_tier} Risk)   |   Engine: {report.engine_mode}"
        ),
        new_x=XPos.LMARGIN,
        new_y=YPos.NEXT,
    )
    pdf.set_xy(pdf.l_margin, 51)

    # Mandatory Transparency Disclaimer
    pdf.set_fill_color(232, 240, 254)
    pdf.set_font("Helvetica", "B", 8.5)
    pdf.set_text_color(30, 58, 138)
    _write_block(pdf, f"SCOPE ADVISORY: {report.disclaimer}", h=4.8, border=1, fill=True)
    pdf.ln(4)

    # Sub-Scores
    pdf.set_font("Helvetica", "B", 11)
    pdf.set_text_color(11, 36, 71)
    _write_block(pdf, "1. Indicative Risk Breakdown (0-100)", h=7)
    pdf.set_font("Helvetica", "", 9.5)
    pdf.set_text_color(30, 41, 59)
    sb = report.score_breakdown
    _write_block(
        pdf,
        f"- Permission Alignment Risk: {sb.permission_risk}/100\n"
        f"- Third-Party Data Sharing Risk: {sb.data_sharing_risk}/100\n"
        f"- Retention & Transparency Risk: {sb.retention_transparency_risk}/100\n"
        f"- DPDP Act 2023 Readiness Gaps: {sb.dpdp_readiness_risk}/100",
        h=5.5,
    )
    pdf.ln(3)

    # Permissions
    pdf.set_font("Helvetica", "B", 11)
    pdf.set_text_color(11, 36, 71)
    _write_block(pdf, "2. Permission vs. Declared Purpose Audit", h=7)
    for perm in report.permission_analysis:
        pdf.set_font("Helvetica", "B", 9)
        pdf.set_text_color(11, 36, 71)
        _write_block(pdf, f"[{perm.status.upper()}] {perm.label} ({perm.permission})", h=5)
        pdf.set_font("Helvetica", "", 8.8)
        pdf.set_text_color(51, 65, 85)
        _write_block(pdf, f"   Reason: {perm.reason}", h=4.8)
        if perm.policy_evidence_quote:
            pdf.set_font("Helvetica", "I", 8.3)
            _write_block(pdf, f'   Evidence: "{perm.policy_evidence_quote}"', h=4.5)
        pdf.ln(1)

    pdf.ln(2)
    # Findings
    pdf.set_font("Helvetica", "B", 11)
    pdf.set_text_color(11, 36, 71)
    _write_block(pdf, "3. Evidence-Backed Policy Findings", h=7)
    for f in report.findings:
        pdf.set_font("Helvetica", "B", 9)
        pdf.set_text_color(11, 36, 71)
        _write_block(pdf, f"[{f.severity.upper()}] {f.title} ({f.category})", h=5)
        pdf.set_font("Helvetica", "", 8.8)
        pdf.set_text_color(51, 65, 85)
        _write_block(pdf, f"   {f.summary}", h=4.8)
        if f.policy_quote:
            pdf.set_font("Helvetica", "I", 8.3)
            _write_block(pdf, f'   Quote: "{f.policy_quote}"', h=4.5)
        pdf.ln(1)

    # DPDP Notice Page
    pdf.add_page()
    pdf.set_font("Helvetica", "B", 11)
    pdf.set_text_color(11, 36, 71)
    _write_block(pdf, "4. DPDP Act 2023 Consent Withdrawal & Data Erasure Notice", h=7)
    pdf.set_font("Helvetica", "", 9)
    pdf.set_text_color(51, 65, 85)
    _write_block(
        pdf,
        f"Grievance Officer / DPO Contact: {report.dpdp_actions.grievance_officer_contact}\n"
        f"Subject: {report.dpdp_actions.data_erasure_email_subject}",
        h=5,
    )
    pdf.ln(3)
    pdf.set_fill_color(248, 250, 252)
    pdf.set_font("Helvetica", "", 9)
    _write_block(pdf, report.dpdp_actions.data_erasure_email_body, h=5, border=1, fill=True)

    return bytes(pdf.output())
