import React, { useEffect, useState } from "react";
import { BookmarkPlus, Check, Copy, Mail, ShieldAlert, Scale } from "lucide-react";

export default function DpdpActionsTab({
  dpdpActions,
  appName,
  reportId,
  userName = "",
  userEmail = "",
  onLogGrievance,
}) {
  const [subject, setSubject] = useState(dpdpActions.data_erasure_email_subject);
  const [body, setBody] = useState(dpdpActions.data_erasure_email_body);
  const [copied, setCopied] = useState(false);
  const [savedCaseId, setSavedCaseId] = useState("");
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    setSubject(dpdpActions.data_erasure_email_subject);
    setBody(dpdpActions.data_erasure_email_body);
    setSavedCaseId("");
  }, [dpdpActions, reportId]);

  const handleCopy = async () => {
    try {
      await navigator.clipboard.writeText(
        `To: ${dpdpActions.grievance_officer_contact}\nSubject: ${subject}\n\n${body}`
      );
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    } catch {
      setCopied(false);
    }
  };

  const handleSaveToTracker = async () => {
    if (!onLogGrievance || saving) return;
    setSaving(true);
    try {
      const created = await onLogGrievance({
        report_id: reportId || null,
        app_name: appName,
        grievance_contact: dpdpActions.grievance_officer_contact,
        user_name: userName || "[Your Full Name]",
        user_email: userEmail || "[Your Email]",
        subject,
        body,
        status: "Drafted",
        notes: "Generated from Suraksha Sakhi Privacy Audit",
      });
      if (created?.grievance_id) {
        setSavedCaseId(created.grievance_id);
      }
    } finally {
      setSaving(false);
    }
  };

  const mailtoHref = `mailto:${encodeURIComponent(
    dpdpActions.grievance_officer_contact
  )}?subject=${encodeURIComponent(subject)}&body=${encodeURIComponent(body)}`;

  return (
    <div style={{ display: "grid", gap: "16px" }}>
      <div
        style={{
          display: "grid",
          gridTemplateColumns: "repeat(auto-fit, minmax(280px, 1fr))",
          gap: "14px",
        }}
      >
        <div className="finding-card" style={{ marginBottom: 0 }}>
          <div style={{ display: "flex", alignItems: "center", gap: "8px", marginBottom: "10px" }}>
            <ShieldAlert size={18} color="#1a56db" />
            <h4 style={{ fontSize: "0.95rem" }}>Step-by-Step Permission Revocation</h4>
          </div>
          <ol
            style={{
              margin: 0,
              paddingLeft: "18px",
              fontSize: "0.85rem",
              color: "#334155",
              display: "grid",
              gap: "8px",
            }}
          >
            {dpdpActions.permission_revocation_steps.map((step, i) => (
              <li key={i}>{step}</li>
            ))}
          </ol>
        </div>

        <div className="finding-card" style={{ marginBottom: 0 }}>
          <div style={{ display: "flex", alignItems: "center", gap: "8px", marginBottom: "10px" }}>
            <Scale size={18} color="#0b2447" />
            <h4 style={{ fontSize: "0.95rem" }}>Consent Withdrawal (DPDP Act 2023)</h4>
          </div>
          <ol
            style={{
              margin: 0,
              paddingLeft: "18px",
              fontSize: "0.85rem",
              color: "#334155",
              display: "grid",
              gap: "8px",
            }}
          >
            {dpdpActions.consent_withdrawal_steps.map((step, i) => (
              <li key={i}>{step}</li>
            ))}
          </ol>
          <div style={{ marginTop: "12px", display: "flex", flexWrap: "wrap", gap: "6px" }}>
            {dpdpActions.dpdp_sections_applicable.map((sec, idx) => (
              <span key={idx} className="badge badge-info">
                {sec}
              </span>
            ))}
          </div>
        </div>
      </div>

      <div className="finding-card" style={{ marginBottom: 0 }}>
        <div
          style={{
            display: "flex",
            justifyContent: "space-between",
            alignItems: "center",
            flexWrap: "wrap",
            gap: "10px",
            marginBottom: "12px",
          }}
        >
          <div>
            <h4 style={{ fontSize: "0.98rem" }}>
              Official DPDP Consent Withdrawal & Data Erasure Notice
            </h4>
            <div style={{ fontSize: "0.8rem", color: "#64748b" }}>
              Addressed to {appName} Grievance / DPO Contact:{" "}
              <strong>{dpdpActions.grievance_officer_contact}</strong>
            </div>
          </div>
          <div style={{ display: "flex", gap: "8px", flexWrap: "wrap" }}>
            <button
              type="button"
              className="btn-secondary"
              style={{
                background: savedCaseId ? "#dcfce7" : "#eef6ee",
                borderColor: "#138808",
                color: "#14532d",
              }}
              disabled={saving}
              onClick={handleSaveToTracker}
            >
              {savedCaseId ? <Check size={15} /> : <BookmarkPlus size={15} />}
              {savedCaseId ? `Saved (${savedCaseId})` : "Save to DPDP Grievance Tracker"}
            </button>
            <button type="button" className="btn-secondary" onClick={handleCopy}>
              {copied ? <Check size={15} color="#138808" /> : <Copy size={15} />}
              {copied ? "Copied Draft" : "Copy Draft"}
            </button>
            <a
              href={mailtoHref}
              className="btn-secondary"
              style={{
                textDecoration: "none",
                background: "#0b2447",
                color: "#fff",
                borderColor: "#0b2447",
              }}
            >
              <Mail size={15} />
              Open in Email App
            </a>
          </div>
        </div>

        <div className="field-group">
          <label className="field-label">Notice Subject</label>
          <input className="input" value={subject} onChange={(e) => setSubject(e.target.value)} />
        </div>
        <div className="field-group" style={{ marginBottom: 0 }}>
          <label className="field-label">Notice Body (Editable before copying, emailing, or saving)</label>
          <textarea
            className="textarea"
            style={{ minHeight: "210px", fontFamily: "inherit" }}
            value={body}
            onChange={(e) => setBody(e.target.value)}
          />
        </div>
      </div>
    </div>
  );
}
