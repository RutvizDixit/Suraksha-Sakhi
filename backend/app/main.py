"""Suraksha Sakhi FastAPI Backend — Production Civic Privacy Audit & DPDP Grievance Engine."""

from __future__ import annotations

import os
import re
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, File, Form, HTTPException, Response, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles


def _load_env_files() -> None:
    """Load key=value pairs from backend/.env and project-root .env without overriding explicit env vars."""
    backend_dir = Path(__file__).resolve().parents[1]
    for env_path in (backend_dir / ".env", backend_dir.parent / ".env"):
        if not env_path.is_file():
            continue
        for line in env_path.read_text(encoding="utf-8").splitlines():
            stripped = line.strip()
            if not stripped or stripped.startswith("#") or "=" not in stripped:
                continue
            key, _, val = stripped.partition("=")
            key = key.strip()
            val = val.strip().strip('"').strip("'")
            if key and val and not os.getenv(key):
                os.environ[key] = val


_load_env_files()

from .schemas import (
    AnalysisRequest,
    AssistantQuestionRequest,
    AssistantResponse,
    EvidenceFinding,
    GrievanceCreateRequest,
    GrievanceRecord,
    GrievanceUpdateRequest,
    LocalizedContent,
    ManifestExtractResponse,
    PdfExtractResponse,
    PrivacyReport,
    ShareResolveRequest,
    ShareResolveResponse,
)
from .services.catalog import APP_CATEGORIES, PERMISSION_CATALOG
from .services.database import (
    create_grievance,
    delete_grievance,
    delete_report,
    get_dashboard_stats,
    get_report,
    init_db,
    list_grievances,
    list_reports,
    save_report,
    update_grievance,
)
from .services.document_processor import clean_extracted_text, detect_policy_sections, extract_pdf_bytes
from .services.gemini_analyzer import (
    LANGUAGE_NAMES,
    convert_gemini_alternatives,
    run_gemini_enrichment,
    run_gemini_qa,
)
from .services.live_fetcher import (
    extract_clean_html_policy,
    extract_package_id_from_url,
    fetch_url_content,
    parse_android_manifest_or_dumpsys,
    resolve_play_store_package,
)
from .services.multilingual import answer_question_fallback, build_localized_fallback
from .services.nlp_preprocessor import preprocess_policy
from .services.pdf_exporter import generate_audit_pdf_bytes
from .services.risk_engine import (
    analyze_permissions,
    build_data_sharing_graph,
    build_dpdp_actions,
    evaluate_policy_rules,
    get_alternative_apps,
    make_report_id,
)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    yield


app = FastAPI(
    title="Suraksha Sakhi API",
    description="Digital Consent & DPDP Privacy Risk Auditor",
    version="2.1.0",
    lifespan=lifespan,
)

_origins_env = os.getenv("ALLOWED_ORIGINS", "*").strip()
_allowed_origins = [o.strip() for o in _origins_env.split(",") if o.strip()] or ["*"]

app.add_middleware(
    CORSMiddleware,
    allow_origins=_allowed_origins,
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health")
def health_check():
    return {
        "status": "ok",
        "service": "Suraksha Sakhi Analysis Engine",
        "version": "2.1.0",
        "gemini_env_configured": bool((os.getenv("GEMINI_API_KEY") or "").strip()),
        "supported_languages": LANGUAGE_NAMES,
    }


@app.get("/api/stats")
def dashboard_stats():
    return get_dashboard_stats()


@app.get("/api/catalog")
def get_catalog():
    return {
        "app_categories": APP_CATEGORIES,
        "permissions": [
            {"id": key, **val, "typical_categories": sorted(val["typical_categories"])}
            for key, val in PERMISSION_CATALOG.items()
        ],
    }


@app.post("/api/extract-pdf", response_model=PdfExtractResponse)
async def extract_pdf(file: UploadFile = File(...)):
    """Extract policy text from uploaded PDF, HTML, or TXT privacy policy files."""
    filename = file.filename or "policy"
    lower_name = filename.lower()
    content = await file.read()
    if not content:
        raise HTTPException(status_code=400, detail="Uploaded document is empty.")
    if len(content) > 15 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="Uploaded document exceeds 15 MB limit.")

    if lower_name.endswith(".pdf"):
        try:
            cleaned_text, page_count, engine_used, sections = extract_pdf_bytes(content)
        except Exception as exc:
            raise HTTPException(status_code=422, detail=f"Could not extract text from PDF: {exc}") from exc
    elif lower_name.endswith((".html", ".htm")):
        raw_html = content.decode("utf-8", errors="replace")
        cleaned_text, _ = extract_clean_html_policy(raw_html)
        page_count = 1
        engine_used = "BeautifulSoup HTML"
        sections = detect_policy_sections(cleaned_text)
    elif lower_name.endswith((".txt", ".md")):
        cleaned_text = clean_extracted_text(content.decode("utf-8", errors="replace"))
        page_count = 1
        engine_used = "Plain Text"
        sections = detect_policy_sections(cleaned_text)
    else:
        raise HTTPException(
            status_code=400,
            detail="Unsupported file type. Upload a .pdf, .html, .txt, or .md privacy policy document.",
        )

    if len(cleaned_text) < 20:
        raise HTTPException(
            status_code=422,
            detail="No readable text layer found in this document. Try pasting the policy text directly.",
        )

    return PdfExtractResponse(
        filename=filename,
        page_count=page_count,
        extraction_engine=engine_used,
        char_count=len(cleaned_text),
        cleaned_text=cleaned_text,
        sections_detected=sections,
    )


@app.post("/api/extract-manifest", response_model=ManifestExtractResponse)
async def extract_manifest(file: UploadFile = File(...)):
    """Extract Android permissions from an uploaded AndroidManifest.xml or adb dumpsys output."""
    content = await file.read()
    if not content:
        raise HTTPException(status_code=400, detail="Uploaded manifest file is empty.")
    if len(content) > 5 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="Manifest file exceeds 5 MB limit.")

    text = content.decode("utf-8", errors="replace")
    parsed = parse_android_manifest_or_dumpsys(text)
    if not parsed["raw_permissions_found"]:
        raise HTTPException(
            status_code=422,
            detail="No Android <uses-permission> entries or android.permission.* strings found in file.",
        )
    return ManifestExtractResponse(
        filename=file.filename or "AndroidManifest.xml",
        package_name=parsed["package_name"],
        raw_permissions_found=parsed["raw_permissions_found"],
        mapped_permissions=parsed["mapped_permissions"],
    )


@app.post("/api/share/resolve", response_model=ShareResolveResponse)
async def resolve_share_payload(payload: ShareResolveRequest):
    """Resolve live Google Play Store links, Android package IDs, policy URLs, or shared policy text."""
    raw = payload.shared_text_or_url.strip()

    # 1. Bare Android package ID (e.g. com.whatsapp, in.gov.umang.negd.g2c)
    if re.fullmatch(r"[a-zA-Z][a-zA-Z0-9_]*(\.[a-zA-Z0-9_]+){2,}", raw):
        live_play = await resolve_play_store_package(raw)
        if not live_play:
            raise HTTPException(
                status_code=502,
                detail=f"Could not reach Google Play Store listing for package '{raw}'. Check connectivity or upload the policy directly.",
            )
        return ShareResolveResponse(
            detected_type="play_store_live",
            app_name=live_play["app_name"],
            app_category=live_play["app_category"],
            permissions=live_play["permissions"],
            policy_text=live_play["policy_text"],
            source_note=live_play["source_note"],
            policy_url=live_play.get("policy_url"),
            developer_email=live_play.get("developer_email"),
        )

    # 2. Public HTTP(S) URL (Play Store link or Privacy Policy URL)
    url_match = re.search(r"https?://[^\s]+", raw)
    if url_match:
        target_url = url_match.group(0).rstrip(".,)")
        pkg_id = extract_package_id_from_url(target_url)
        if pkg_id:
            live_play = await resolve_play_store_package(pkg_id)
            if live_play:
                return ShareResolveResponse(
                    detected_type="play_store_live",
                    app_name=live_play["app_name"],
                    app_category=live_play["app_category"],
                    permissions=live_play["permissions"],
                    policy_text=live_play["policy_text"],
                    source_note=live_play["source_note"],
                    policy_url=live_play.get("policy_url"),
                    developer_email=live_play.get("developer_email"),
                )
            raise HTTPException(
                status_code=502,
                detail=f"Unable to fetch Google Play listing for '{pkg_id}'. Please paste the privacy policy URL or upload its PDF.",
            )

        try:
            fetched_text, page_title, kind = await fetch_url_content(target_url)
        except Exception as exc:
            raise HTTPException(
                status_code=502,
                detail=f"Failed to fetch privacy policy from {target_url}: {exc}",
            ) from exc

        if len(fetched_text) < 80:
            raise HTTPException(
                status_code=422,
                detail=f"No readable policy text extracted from {target_url} (page may require JavaScript). Paste the text or upload a PDF.",
            )

        host_label = target_url.split("//")[-1].split("/")[0].replace("www.", "")
        inferred_name = payload.app_name_hint or (
            page_title.split("|")[0].split("-")[0].strip()[:80] if page_title else host_label
        )
        return ShareResolveResponse(
            detected_type="url",
            app_name=inferred_name or host_label,
            app_category="General Utility",
            permissions=["ACCESS_COARSE_LOCATION", "POST_NOTIFICATIONS"],
            policy_text=fetched_text[:18000],
            source_note=f"Fetched live declared policy ({kind}) from {target_url}.",
            policy_url=target_url,
        )

    # 3. Direct shared privacy policy text excerpt
    cleaned = clean_extracted_text(raw)
    if len(cleaned) < 20:
        raise HTTPException(
            status_code=400,
            detail="Please provide a valid Play Store link, policy URL, package ID, or at least 20 characters of policy text.",
        )

    return ShareResolveResponse(
        detected_type="policy_excerpt",
        app_name=payload.app_name_hint or "Shared Policy Excerpt",
        app_category="General Utility",
        permissions=[],
        policy_text=cleaned,
        source_note="Received selected privacy policy text via Share-to-Sakhi.",
    )


@app.post("/api/analyze", response_model=PrivacyReport)
def analyze_privacy(request: AnalysisRequest):
    """Unified analysis engine shared by all entry points; persists report to SQLite."""
    preprocessed = preprocess_policy(request.policy_text)
    perm_results, perm_score = analyze_permissions(
        request.app_category, request.permissions, preprocessed
    )
    findings, breakdown, overall_score, risk_tier = evaluate_policy_rules(
        request, preprocessed, perm_results, perm_score
    )

    gemini_out, model_used = run_gemini_enrichment(
        request=request,
        preprocessed=preprocessed,
        rule_findings=findings,
        indicative_score=overall_score,
        risk_tier=risk_tier,
    )

    alternatives = []
    if gemini_out is not None:
        engine_mode = "gemini_plus_rules"
        for idx, item in enumerate(gemini_out.additional_findings[:3]):
            sev = item.severity if item.severity in ("high", "medium", "low", "info") else "info"
            findings.append(
                EvidenceFinding(
                    id=f"gemini-finding-{idx}",
                    title=item.title,
                    category=item.category,
                    severity=sev,  # type: ignore[arg-type]
                    summary=item.summary,
                    policy_quote=item.policy_quote,
                    recommendation=item.recommendation,
                )
            )
        alternatives = convert_gemini_alternatives(gemini_out, request.app_category, request.app_name)
        localized = LocalizedContent(
            language=request.language,
            language_name=LANGUAGE_NAMES[request.language],
            headline=gemini_out.localized_headline,
            executive_summary=gemini_out.localized_executive_summary,
            risk_verdict=gemini_out.localized_risk_verdict,
            key_concerns=gemini_out.localized_key_concerns,
            action_summary=gemini_out.localized_action_summary,
            tts_script=gemini_out.localized_tts_script,
        )
    else:
        engine_mode = "nlp_rules_fallback"
        localized = build_localized_fallback(
            language=request.language,
            app_name=request.app_name,
            score=overall_score,
            tier=risk_tier,
            permissions=perm_results,
            findings=findings,
        )

    if not alternatives:
        alternatives = get_alternative_apps(request.app_category, request.app_name)

    graph = build_data_sharing_graph(request, preprocessed, perm_results)
    dpdp_actions = build_dpdp_actions(request, preprocessed, perm_results)

    report = PrivacyReport(
        report_id=make_report_id(),
        app_name=request.app_name,
        app_category=request.app_category,
        entry_point=request.entry_point,
        engine_mode=engine_mode,
        gemini_model_used=model_used,
        indicative_risk_score=overall_score,
        risk_tier=risk_tier,  # type: ignore[arg-type]
        score_breakdown=breakdown,
        extracted_info=preprocessed.extracted_info,
        permission_analysis=perm_results,
        findings=findings,
        data_sharing_graph=graph,
        dpdp_actions=dpdp_actions,
        alternatives=alternatives,
        localized=localized,
    )
    save_report(report, request.policy_text, request.permissions)
    return report


@app.get("/api/reports")
def get_saved_reports(limit: int = 50):
    return {"reports": list_reports(limit=limit)}


@app.get("/api/reports/{report_id}")
def get_saved_report(report_id: str):
    item = get_report(report_id)
    if not item:
        raise HTTPException(status_code=404, detail="Audit report not found.")
    return item


@app.delete("/api/reports/{report_id}")
def remove_saved_report(report_id: str):
    if not delete_report(report_id):
        raise HTTPException(status_code=404, detail="Audit report not found.")
    return {"deleted": True, "report_id": report_id}


@app.get("/api/reports/{report_id}/pdf")
def export_saved_report_pdf(report_id: str):
    item = get_report(report_id)
    if not item:
        raise HTTPException(status_code=404, detail="Audit report not found.")
    report_obj = PrivacyReport.model_validate(item["report"])
    pdf_bytes = generate_audit_pdf_bytes(report_obj)
    safe_name = re.sub(r"[^A-Za-z0-9_-]+", "_", report_obj.app_name).strip("_") or "privacy_audit"
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="SurakshaSakhi_{safe_name}_{report_id}.pdf"'},
    )


@app.post("/api/export-pdf")
def export_report_pdf(report: PrivacyReport):
    pdf_bytes = generate_audit_pdf_bytes(report)
    safe_name = re.sub(r"[^A-Za-z0-9_-]+", "_", report.app_name).strip("_") or "privacy_audit"
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="SurakshaSakhi_{safe_name}_{report.report_id}.pdf"'},
    )


@app.get("/api/grievances", response_model=list[GrievanceRecord])
def get_grievances():
    return list_grievances()


@app.post("/api/grievances", response_model=GrievanceRecord)
def add_grievance(payload: GrievanceCreateRequest):
    return create_grievance(
        app_name=payload.app_name,
        grievance_contact=payload.grievance_contact,
        user_name=payload.user_name,
        user_email=payload.user_email,
        subject=payload.subject,
        body=payload.body,
        status=payload.status,
        report_id=payload.report_id,
        notes=payload.notes,
    )


@app.patch("/api/grievances/{grievance_id}", response_model=GrievanceRecord)
def patch_grievance(grievance_id: str, payload: GrievanceUpdateRequest):
    updated = update_grievance(grievance_id, status=payload.status, notes=payload.notes)
    if not updated:
        raise HTTPException(status_code=404, detail="Grievance record not found.")
    return updated


@app.delete("/api/grievances/{grievance_id}")
def remove_grievance(grievance_id: str):
    if not delete_grievance(grievance_id):
        raise HTTPException(status_code=404, detail="Grievance record not found.")
    return {"deleted": True, "grievance_id": grievance_id}


@app.post("/api/assistant/ask", response_model=AssistantResponse)
def ask_assistant(req: AssistantQuestionRequest):
    """Conversational Q&A for report exploration and user-initiated In-App Assistant."""
    gemini_qa = run_gemini_qa(req)
    if gemini_qa is not None:
        return AssistantResponse(
            answer=gemini_qa.answer,
            cited_evidence=gemini_qa.cited_evidence,
            suggested_followups=gemini_qa.suggested_followups,
            engine_mode="gemini_plus_rules",
            link_to_full_analysis_recommended=req.report is None,
        )
    return answer_question_fallback(req)


# Production SPA Serving (serves built React frontend when frontend/dist exists)
_DIST_DIR = Path(
    os.getenv("SURAKSHA_FRONTEND_DIST", Path(__file__).resolve().parents[2] / "frontend" / "dist")
).resolve()

if _DIST_DIR.exists() and (_DIST_DIR / "index.html").exists():
    _assets_dir = _DIST_DIR / "assets"
    if _assets_dir.exists():
        app.mount("/assets", StaticFiles(directory=str(_assets_dir)), name="assets")

    @app.post("/share-target", include_in_schema=False)
    async def share_target_fallback(
        title: str = Form(default=""),
        text: str = Form(default=""),
        url: str = Form(default=""),
        policy_files: Optional[UploadFile] = File(default=None),
    ):
        """Server-side fallback for Web Share Target POST if Service Worker is not yet controlling."""
        from urllib.parse import quote

        payload_str = (url or text or title).strip()
        if policy_files and policy_files.filename:
            raw = await policy_files.read()
            if policy_files.filename.lower().endswith(".pdf") and raw:
                extracted, _, _, _ = extract_pdf_bytes(raw)
                payload_str = extracted[:5000]
            elif policy_files.filename.lower().endswith((".html", ".htm")) and raw:
                extracted, _ = extract_clean_html_policy(raw.decode("utf-8", errors="replace"))
                payload_str = extracted[:5000]
            elif raw:
                payload_str = clean_extracted_text(raw.decode("utf-8", errors="replace"))[:5000]
        return RedirectResponse(url=f"/?share={quote(payload_str)}", status_code=303)

    @app.get("/", include_in_schema=False)
    def serve_root():
        return FileResponse(str(_DIST_DIR / "index.html"))

    @app.get("/{full_path:path}", include_in_schema=False)
    def serve_spa(full_path: str):
        candidate = (_DIST_DIR / full_path).resolve()
        if full_path and candidate.is_file() and _DIST_DIR in candidate.parents:
            return FileResponse(str(candidate))
        return FileResponse(str(_DIST_DIR / "index.html"))
