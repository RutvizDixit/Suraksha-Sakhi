"""PDF and document text extraction using PyMuPDF (when available) and pdfplumber."""

from __future__ import annotations

import re
from io import BytesIO
from typing import Tuple

import pdfplumber

try:
    import fitz  # PyMuPDF

    _PYMUPDF_AVAILABLE = True
except Exception:
    fitz = None  # type: ignore
    _PYMUPDF_AVAILABLE = False


def clean_extracted_text(raw_text: str) -> str:
    """Normalize whitespace, remove stray control chars, and preserve paragraph boundaries."""
    text = raw_text.replace("\r\n", "\n").replace("\r", "\n")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    lines = [line.strip() for line in text.split("\n")]
    return "\n".join(lines).strip()


def detect_policy_sections(text: str) -> list[str]:
    """Identify likely section headings inside a privacy policy document."""
    headings: list[str] = []
    heading_pattern = re.compile(
        r"^(?:\d{1,2}\.\s+|[A-Z][A-Za-z0-9\s,&/\-]{3,60}:?$)"
    )
    for line in text.splitlines():
        candidate = line.strip()
        if not candidate or len(candidate) > 75:
            continue
        if heading_pattern.match(candidate) and any(
            kw in candidate.lower()
            for kw in (
                "collect", "information", "data", "use", "purpose", "shar",
                "third", "retent", "right", "consent", "delet", "eras",
                "contact", "grievance", "security", "cookie", "children",
                "permission", "privacy", "disclosure",
            )
        ):
            cleaned = candidate.rstrip(":")
            if cleaned not in headings:
                headings.append(cleaned)
    return headings[:12]


def extract_pdf_bytes(pdf_bytes: bytes) -> Tuple[str, int, str, list[str]]:
    """Extract text from a PDF using PyMuPDF (if available) and pdfplumber.

    Returns:
        (cleaned_text, page_count, extraction_engine, sections_detected)
    """
    pymupdf_pages: list[str] = []
    page_count = 0
    combined = ""
    engine_used = "pdfplumber"

    if _PYMUPDF_AVAILABLE and fitz is not None:
        try:
            with fitz.open(stream=pdf_bytes, filetype="pdf") as doc:
                page_count = len(doc)
                for page in doc:
                    page_text = page.get_text("text") or ""
                    if page_text.strip():
                        pymupdf_pages.append(page_text)
            combined = "\n\n".join(pymupdf_pages).strip()
            if combined:
                engine_used = "PyMuPDF"
        except Exception:
            combined = ""

    # Cross-check or fallback with pdfplumber if PyMuPDF is unavailable or yielded sparse text
    if len(combined) < 80:
        plumber_pages: list[str] = []
        with pdfplumber.open(BytesIO(pdf_bytes)) as pdf:
            page_count = page_count or len(pdf.pages)
            for page in pdf.pages:
                txt = page.extract_text() or ""
                tables = page.extract_tables() or []
                table_lines = []
                for tbl in tables:
                    for row in tbl:
                        cells = [c.strip() for c in row if c and c.strip()]
                        if cells:
                            table_lines.append(" | ".join(cells))
                block = "\n".join(part for part in [txt.strip(), "\n".join(table_lines)] if part)
                if block:
                    plumber_pages.append(block)
        plumber_combined = "\n\n".join(plumber_pages).strip()
        if len(plumber_combined) > len(combined):
            combined = plumber_combined
            engine_used = "pdfplumber"
        elif plumber_combined:
            engine_used = "PyMuPDF + pdfplumber"
    else:
        # Also extract structured tables via pdfplumber if present
        try:
            extra_tables: list[str] = []
            with pdfplumber.open(BytesIO(pdf_bytes)) as pdf:
                for page in pdf.pages[:8]:
                    for tbl in page.extract_tables() or []:
                        for row in tbl:
                            cells = [c.strip() for c in row if c and c.strip()]
                            if len(cells) >= 2:
                                extra_tables.append(" | ".join(cells))
            if extra_tables:
                engine_used = "PyMuPDF + pdfplumber"
                missing_rows = [r for r in extra_tables if r.split(" | ")[0] not in combined]
                if missing_rows:
                    combined = f"{combined}\n\n[Extracted Tables]\n" + "\n".join(missing_rows)
        except Exception:
            pass

    cleaned = clean_extracted_text(combined)
    sections = detect_policy_sections(cleaned)
    return cleaned, page_count, engine_used, sections
