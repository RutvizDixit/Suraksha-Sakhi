from __future__ import annotations

import os
import tempfile

# Isolate test database before importing app
_TEST_DIR = tempfile.mkdtemp(prefix="sakhi_test_")
os.environ["SURAKSHA_DATA_DIR"] = _TEST_DIR

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def _build_minimal_pdf(lines: list[str]) -> bytes:
    """Create a valid single-page PDF 1.4 document with embedded text lines."""
    stream_ops = ["BT", "/F1 12 Tf", "72 740 Td", "16 TL"]
    for idx, line in enumerate(lines):
        escaped = line.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
        if idx == 0:
            stream_ops.append(f"({escaped}) Tj")
        else:
            stream_ops.append(f"T* ({escaped}) Tj")
    stream_ops.append("ET")
    stream_bytes = "\n".join(stream_ops).encode("latin-1")

    objects = [
        b"1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n",
        b"2 0 obj\n<< /Type /Pages /Kids [3 0 R] /Count 1 >>\nendobj\n",
        (
            b"3 0 obj\n<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
            b"/Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>\nendobj\n"
        ),
        (
            f"4 0 obj\n<< /Length {len(stream_bytes)} >>\nstream\n".encode("latin-1")
            + stream_bytes
            + b"\nendstream\nendobj\n"
        ),
        b"5 0 obj\n<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>\nendobj\n",
    ]

    pdf = bytearray(b"%PDF-1.4\n")
    offsets = [0]
    for obj in objects:
        offsets.append(len(pdf))
        pdf.extend(obj)

    xref_pos = len(pdf)
    pdf.extend(f"xref\n0 {len(objects) + 1}\n".encode("latin-1"))
    pdf.extend(b"0000000000 65535 f \n")
    for off in offsets[1:]:
        pdf.extend(f"{off:010d} 00000 n \n".encode("latin-1"))
    pdf.extend(
        (
            f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\n"
            f"startxref\n{xref_pos}\n%%EOF\n"
        ).encode("latin-1")
    )
    return bytes(pdf)


def test_health_and_catalog():
    res = client.get("/api/health")
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "ok"
    assert "kn" in body["supported_languages"]

    cat = client.get("/api/catalog")
    assert cat.status_code == 200
    cat_body = cat.json()
    assert "sample_apps" not in cat_body
    assert len(cat_body["app_categories"]) >= 8
    assert len(cat_body["permissions"]) >= 10


def test_analyze_persistence_and_pdf_export():
    payload = {
        "app_name": "Torch Utility Audit",
        "app_category": "General Utility",
        "permissions": ["CAMERA", "ACCESS_FINE_LOCATION", "READ_CONTACTS", "READ_CALL_LOG"],
        "policy_text": (
            "1. Information We Collect: We collect precise GPS location continuously in the background, "
            "your contacts list, and call log metadata.\n"
            "2. Third-Party Sharing: We share and sell device identifiers and location history with "
            "advertising networks and data brokers.\n"
            "3. Retention: We retain personal data indefinitely."
        ),
        "language": "kn",
        "entry_point": "standalone",
    }
    res = client.post("/api/analyze", json=payload)
    assert res.status_code == 200
    report = res.json()
    rid = report["report_id"]
    assert report["indicative_risk_score"] >= 65
    assert report["risk_tier"] in ("High", "Critical")

    hist = client.get("/api/reports")
    assert hist.status_code == 200
    assert any(r["report_id"] == rid for r in hist.json()["reports"])

    loaded = client.get(f"/api/reports/{rid}")
    assert loaded.status_code == 200
    assert loaded.json()["report"]["app_name"] == "Torch Utility Audit"

    pdf_res = client.get(f"/api/reports/{rid}/pdf")
    assert pdf_res.status_code == 200
    assert pdf_res.headers["content-type"] == "application/pdf"
    assert pdf_res.content.startswith(b"%PDF-")

    stats = client.get("/api/stats").json()
    assert stats["total_audits"] >= 1


def test_manifest_extraction_and_grievance_tracker():
    manifest_xml = (
        '<manifest xmlns:android="http://schemas.android.com/apk/res/android" '
        'package="in.org.npci.upiapp">\n'
        '  <uses-permission android:name="android.permission.CAMERA"/>\n'
        '  <uses-permission android:name="android.permission.READ_CONTACTS"/>\n'
        '  <uses-permission android:name="android.permission.ACCESS_FINE_LOCATION"/>\n'
        "</manifest>"
    ).encode("utf-8")
    man_res = client.post(
        "/api/extract-manifest",
        files={"file": ("AndroidManifest.xml", manifest_xml, "text/xml")},
    )
    assert man_res.status_code == 200
    man_data = man_res.json()
    assert man_data["package_name"] == "in.org.npci.upiapp"
    assert {"CAMERA", "READ_CONTACTS", "ACCESS_FINE_LOCATION"}.issubset(
        set(man_data["mapped_permissions"])
    )

    create_res = client.post(
        "/api/grievances",
        json={
            "app_name": "Wallet Audit App",
            "grievance_contact": "grievance@wallet.in",
            "user_name": "Asha",
            "user_email": "asha@mail.in",
            "subject": "DPDP Erasure Request",
            "body": "Please erase my personal data under Section 12 of DPDP Act 2023.",
            "status": "Drafted",
        },
    )
    assert create_res.status_code == 200
    gid = create_res.json()["grievance_id"]
    assert gid.startswith("DPDP-")

    patch_res = client.patch(
        f"/api/grievances/{gid}",
        json={"status": "Sent", "notes": "Emailed Grievance Officer"},
    )
    assert patch_res.status_code == 200
    assert patch_res.json()["status"] == "Sent"

    list_res = client.get("/api/grievances")
    assert any(g["grievance_id"] == gid for g in list_res.json())


def test_share_policy_excerpt_and_assistant():
    share_res = client.post(
        "/api/share/resolve",
        json={
            "app_name_hint": "Payments App",
            "shared_text_or_url": (
                "We share transaction data with NPCI, partner banks, and marketing affiliates. "
                "Users may request erasure by emailing grievance@payments.in."
            ),
        },
    )
    assert share_res.status_code == 200
    resolved = share_res.json()
    assert resolved["detected_type"] == "policy_excerpt"
    assert resolved["app_name"] == "Payments App"

    analyze_res = client.post(
        "/api/analyze",
        json={
            "app_name": resolved["app_name"],
            "app_category": "Payments & Finance",
            "permissions": ["CAMERA", "READ_SMS"],
            "policy_text": resolved["policy_text"],
            "language": "hi",
            "entry_point": "share_to_sakhi",
        },
    )
    assert analyze_res.status_code == 200
    report = analyze_res.json()
    assert report["entry_point"] == "share_to_sakhi"

    qa_res = client.post(
        "/api/assistant/ask",
        json={
            "question": "Who does this app share data with?",
            "language": "en",
            "report": report,
        },
    )
    assert qa_res.status_code == 200
    qa_body = qa_res.json()
    assert "NPCI" in qa_body["answer"] or "shared" in qa_body["answer"].lower()


def test_pdf_and_html_extraction_pipeline():
    pdf_bytes = _build_minimal_pdf(
        [
            "Privacy Policy Notice",
            "1. Information We Collect: We collect email address and approximate location.",
            "2. Data Retention: Data is deleted within 30 days of account closure.",
            "3. Grievance Officer: Email grievance@portal.in for DPDP Act erasure requests.",
        ]
    )
    res = client.post(
        "/api/extract-pdf",
        files={"file": ("policy.pdf", pdf_bytes, "application/pdf")},
    )
    assert res.status_code == 200
    data = res.json()
    assert data["page_count"] == 1
    assert "Grievance Officer" in data["cleaned_text"]

    html_res = client.post(
        "/api/extract-pdf",
        files={
            "file": (
                "policy.html",
                b"<html><body><main><h1>Privacy</h1><p>We do not sell personal data. Contact dpo@portal.in.</p></main></body></html>",
                "text/html",
            )
        },
    )
    assert html_res.status_code == 200
    assert "dpo@portal.in" in html_res.json()["cleaned_text"]

    # Verify manifest.json and sw.js are served when frontend/dist exists
    manifest_res = client.get("/manifest.json")
    if manifest_res.status_code == 200:
        manifest_json = manifest_res.json()
        assert manifest_json["share_target"]["method"] == "POST"
        assert manifest_json["share_target"]["enctype"] == "multipart/form-data"
        sw_res = client.get("/sw.js")
        assert sw_res.status_code == 200
        st_res = client.post(
            "/share-target",
            files={"policy_files": ("policy.txt", b"We collect GPS location and contacts indefinitely.", "text/plain")},
            follow_redirects=False,
        )
        assert st_res.status_code == 303
        assert st_res.headers["location"].startswith("/?share=")
