"""SQLite persistence layer for Privacy Audit History and DPDP Grievance Tracking."""

from __future__ import annotations

import json
import os
import sqlite3
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from ..schemas import PrivacyReport

DATA_DIR = Path(os.getenv("SURAKSHA_DATA_DIR", Path(__file__).resolve().parents[2] / "data"))
DB_PATH = DATA_DIR / "suraksha_sakhi.db"


def _connect() -> sqlite3.Connection:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    with _connect() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS reports (
                report_id TEXT PRIMARY KEY,
                created_at TEXT NOT NULL,
                app_name TEXT NOT NULL,
                app_category TEXT NOT NULL,
                entry_point TEXT NOT NULL,
                indicative_risk_score INTEGER NOT NULL,
                risk_tier TEXT NOT NULL,
                language TEXT NOT NULL,
                engine_mode TEXT NOT NULL,
                policy_text TEXT NOT NULL,
                permissions_json TEXT NOT NULL,
                report_json TEXT NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS grievances (
                grievance_id TEXT PRIMARY KEY,
                report_id TEXT,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                app_name TEXT NOT NULL,
                grievance_contact TEXT NOT NULL,
                user_name TEXT NOT NULL,
                user_email TEXT NOT NULL,
                subject TEXT NOT NULL,
                body TEXT NOT NULL,
                status TEXT NOT NULL,
                notes TEXT NOT NULL DEFAULT ''
            )
            """
        )
        conn.commit()


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def save_report(
    report: PrivacyReport,
    policy_text: str,
    permissions: list[str],
) -> str:
    init_db()
    created_at = _utc_now()
    with _connect() as conn:
        conn.execute(
            """
            INSERT OR REPLACE INTO reports (
                report_id, created_at, app_name, app_category, entry_point,
                indicative_risk_score, risk_tier, language, engine_mode,
                policy_text, permissions_json, report_json
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                report.report_id,
                created_at,
                report.app_name,
                report.app_category,
                report.entry_point,
                report.indicative_risk_score,
                report.risk_tier,
                report.localized.language,
                report.engine_mode,
                policy_text,
                json.dumps(permissions),
                report.model_dump_json(),
            ),
        )
        conn.commit()
    return created_at


def list_reports(limit: int = 50) -> list[dict]:
    init_db()
    with _connect() as conn:
        rows = conn.execute(
            """
            SELECT report_id, created_at, app_name, app_category, entry_point,
                   indicative_risk_score, risk_tier, language, engine_mode, permissions_json
            FROM reports
            ORDER BY created_at DESC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()
    return [
        {
            "report_id": r["report_id"],
            "created_at": r["created_at"],
            "app_name": r["app_name"],
            "app_category": r["app_category"],
            "entry_point": r["entry_point"],
            "indicative_risk_score": r["indicative_risk_score"],
            "risk_tier": r["risk_tier"],
            "language": r["language"],
            "engine_mode": r["engine_mode"],
            "permissions": json.loads(r["permissions_json"]),
        }
        for r in rows
    ]


def get_report(report_id: str) -> Optional[dict]:
    init_db()
    with _connect() as conn:
        row = conn.execute(
            "SELECT * FROM reports WHERE report_id = ?", (report_id,)
        ).fetchone()
    if not row:
        return None
    return {
        "report": json.loads(row["report_json"]),
        "policy_text": row["policy_text"],
        "permissions": json.loads(row["permissions_json"]),
        "created_at": row["created_at"],
    }


def delete_report(report_id: str) -> bool:
    init_db()
    with _connect() as conn:
        cur = conn.execute("DELETE FROM reports WHERE report_id = ?", (report_id,))
        conn.commit()
        return cur.rowcount > 0


def create_grievance(
    app_name: str,
    grievance_contact: str,
    user_name: str,
    user_email: str,
    subject: str,
    body: str,
    status: str = "Drafted",
    report_id: Optional[str] = None,
    notes: str = "",
) -> dict:
    init_db()
    gid = f"DPDP-{datetime.now(timezone.utc).strftime('%Y%m%d')}-{uuid.uuid4().hex[:6].upper()}"
    now = _utc_now()
    with _connect() as conn:
        conn.execute(
            """
            INSERT INTO grievances (
                grievance_id, report_id, created_at, updated_at,
                app_name, grievance_contact, user_name, user_email,
                subject, body, status, notes
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                gid,
                report_id,
                now,
                now,
                app_name,
                grievance_contact,
                user_name,
                user_email,
                subject,
                body,
                status,
                notes,
            ),
        )
        conn.commit()
    return get_grievance(gid)  # type: ignore[return-value]


def get_grievance(grievance_id: str) -> Optional[dict]:
    init_db()
    with _connect() as conn:
        row = conn.execute(
            "SELECT * FROM grievances WHERE grievance_id = ?", (grievance_id,)
        ).fetchone()
    return dict(row) if row else None


def list_grievances(limit: int = 100) -> list[dict]:
    init_db()
    with _connect() as conn:
        rows = conn.execute(
            "SELECT * FROM grievances ORDER BY updated_at DESC LIMIT ?", (limit,)
        ).fetchall()
    return [dict(r) for r in rows]


def update_grievance(
    grievance_id: str,
    status: Optional[str] = None,
    notes: Optional[str] = None,
) -> Optional[dict]:
    init_db()
    existing = get_grievance(grievance_id)
    if not existing:
        return None
    new_status = status or existing["status"]
    new_notes = notes if notes is not None else existing["notes"]
    now = _utc_now()
    with _connect() as conn:
        conn.execute(
            """
            UPDATE grievances
            SET status = ?, notes = ?, updated_at = ?
            WHERE grievance_id = ?
            """,
            (new_status, new_notes, now, grievance_id),
        )
        conn.commit()
    return get_grievance(grievance_id)


def delete_grievance(grievance_id: str) -> bool:
    init_db()
    with _connect() as conn:
        cur = conn.execute("DELETE FROM grievances WHERE grievance_id = ?", (grievance_id,))
        conn.commit()
        return cur.rowcount > 0


def get_dashboard_stats() -> dict:
    init_db()
    with _connect() as conn:
        rep_row = conn.execute(
            """
            SELECT
                COUNT(*) AS total_audits,
                COALESCE(AVG(indicative_risk_score), 0) AS avg_score,
                SUM(CASE WHEN risk_tier IN ('High', 'Critical') THEN 1 ELSE 0 END) AS high_risk_count
            FROM reports
            """
        ).fetchone()
        grv_row = conn.execute(
            """
            SELECT
                COUNT(*) AS total_grievances,
                SUM(CASE WHEN status != 'Resolved' THEN 1 ELSE 0 END) AS active_grievances
            FROM grievances
            """
        ).fetchone()

    return {
        "total_audits": int(rep_row["total_audits"] or 0),
        "avg_risk_score": round(float(rep_row["avg_score"] or 0), 1),
        "high_risk_count": int(rep_row["high_risk_count"] or 0),
        "total_grievances": int(grv_row["total_grievances"] or 0),
        "active_grievances": int(grv_row["active_grievances"] or 0),
    }
