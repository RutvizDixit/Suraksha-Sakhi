import React, { useState } from "react";
import { Check, Copy, Mail, PlusCircle, Scale, Trash2 } from "lucide-react";

const STATUS_OPTIONS = ["Drafted", "Sent", "Awaiting Response", "Resolved", "Escalated"];

const STATUS_BADGE = {
  Drafted: "badge-info",
  Sent: "badge-violet",
  "Awaiting Response": "badge-medium",
  Resolved: "badge-low",
  Escalated: "badge-high",
};

export default function GrievanceTrackerView({
  grievances,
  onCreateGrievance,
  onUpdateGrievance,
  onDeleteGrievance,
}) {
  const [showNewForm, setShowNewForm] = useState(false);
  const [copiedId, setCopiedId] = useState("");
  const [editingNotesId, setEditingNotesId] = useState("");
  const [notesDraft, setNotesDraft] = useState("");

  const [newForm, setNewForm] = useState({
    app_name: "",
    grievance_contact: "",
    user_name: "",
    user_email: "",
    subject: "DPDP Act 2023 Request: Consent Withdrawal & Data Erasure",
    body: "",
  });

  const handleCopy = async (g) => {
    try {
      await navigator.clipboard.writeText(`To: ${g.grievance_contact}\nSubject: ${g.subject}\n\n${g.body}`);
      setCopiedId(g.grievance_id);
      setTimeout(() => setCopiedId(""), 2000);
    } catch {
      setCopiedId("");
    }
  };

  const handleCreate = async (e) => {
    e.preventDefault();
    if (!newForm.app_name.trim() || !newForm.grievance_contact.trim() || newForm.body.trim().length < 10) {
      return;
    }
    await onCreateGrievance(newForm);
    setNewForm({
      app_name: "",
      grievance_contact: "",
      user_name: "",
      user_email: "",
      subject: "DPDP Act 2023 Request: Consent Withdrawal & Data Erasure",
      body: "",
    });
    setShowNewForm(false);
  };

  return (
    <div className="card" style={{ width: "100%" }}>
      <div
        style={{
          display: "flex",
          justifyContent: "space-between",
          alignItems: "center",
          flexWrap: "wrap",
          gap: "12px",
          marginBottom: "16px",
        }}
      >
        <div>
          <div className="section-label">DPDP Act 2023 • Section 6, 12 & 13 Compliance Register</div>
          <h2 style={{ fontSize: "1.25rem", display: "flex", alignItems: "center", gap: "8px" }}>
            <Scale size={20} color="#0b2447" />
            Citizen DPDP Grievance & Erasure Tracker ({grievances.length})
          </h2>
        </div>
        <button
          type="button"
          className="btn-primary"
          style={{ width: "auto", padding: "9px 16px" }}
          onClick={() => setShowNewForm((v) => !v)}
        >
          <PlusCircle size={16} />
          {showNewForm ? "Close Form" : "Log New DPDP Request"}
        </button>
      </div>

      {showNewForm && (
        <form onSubmit={handleCreate} className="finding-card" style={{ background: "#f8faff", marginBottom: "18px" }}>
          <h3 style={{ fontSize: "1rem", marginBottom: "12px" }}>Register DPDP Consent Withdrawal / Erasure Case</h3>
          <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(220px, 1fr))", gap: "10px" }}>
            <div className="field-group">
              <label className="field-label">Application / Data Fiduciary Name</label>
              <input
                className="input"
                required
                value={newForm.app_name}
                onChange={(e) => setNewForm({ ...newForm, app_name: e.target.value })}
                placeholder="e.g. FlashBright Torch Pro"
              />
            </div>
            <div className="field-group">
              <label className="field-label">Grievance / DPO Email</label>
              <input
                className="input"
                required
                value={newForm.grievance_contact}
                onChange={(e) => setNewForm({ ...newForm, grievance_contact: e.target.value })}
                placeholder="grievance@example.in"
              />
            </div>
            <div className="field-group">
              <label className="field-label">Your Name</label>
              <input
                className="input"
                value={newForm.user_name}
                onChange={(e) => setNewForm({ ...newForm, user_name: e.target.value })}
              />
            </div>
            <div className="field-group">
              <label className="field-label">Your Email</label>
              <input
                className="input"
                value={newForm.user_email}
                onChange={(e) => setNewForm({ ...newForm, user_email: e.target.value })}
              />
            </div>
          </div>
          <div className="field-group">
            <label className="field-label">Notice Subject</label>
            <input
              className="input"
              required
              value={newForm.subject}
              onChange={(e) => setNewForm({ ...newForm, subject: e.target.value })}
            />
          </div>
          <div className="field-group">
            <label className="field-label">Notice Body</label>
            <textarea
              className="textarea"
              required
              value={newForm.body}
              onChange={(e) => setNewForm({ ...newForm, body: e.target.value })}
              placeholder="Write or paste your DPDP Section 6(4) / Section 12 erasure request..."
            />
          </div>
          <button type="submit" className="btn-primary" style={{ width: "auto" }}>
            Save Grievance Case
          </button>
        </form>
      )}

      {grievances.length === 0 ? (
        <div className="empty-state" style={{ padding: "32px 16px" }}>
          <p style={{ color: "#475569", margin: 0 }}>
            No DPDP grievance requests logged yet. Run an audit and click{" "}
            <strong>Save to DPDP Grievance Tracker</strong> in the DPDP Rights tab, or log one manually above.
          </p>
        </div>
      ) : (
        <div style={{ display: "grid", gap: "12px" }}>
          {grievances.map((g) => {
            const mailtoHref = `mailto:${encodeURIComponent(g.grievance_contact)}?subject=${encodeURIComponent(
              g.subject
            )}&body=${encodeURIComponent(g.body)}`;
            return (
              <div key={g.grievance_id} className="finding-card" style={{ marginBottom: 0 }}>
                <div
                  style={{
                    display: "flex",
                    justifyContent: "space-between",
                    alignItems: "center",
                    flexWrap: "wrap",
                    gap: "10px",
                    marginBottom: "8px",
                  }}
                >
                  <div>
                    <code style={{ fontSize: "0.78rem", fontWeight: 700, color: "#1a56db" }}>
                      {g.grievance_id}
                    </code>{" "}
                    <strong style={{ fontSize: "1rem", color: "#0b2447" }}>{g.app_name}</strong>
                    <div style={{ fontSize: "0.78rem", color: "#64748b" }}>
                      DPO Contact: <strong>{g.grievance_contact}</strong> • Updated:{" "}
                      {g.updated_at.replace("T", " ").replace("+00:00", " UTC")}
                    </div>
                  </div>

                  <div style={{ display: "flex", alignItems: "center", gap: "8px", flexWrap: "wrap" }}>
                    <span className={`badge ${STATUS_BADGE[g.status] || "badge-info"}`}>{g.status}</span>
                    <select
                      className="select"
                      style={{ width: "auto", padding: "5px 8px", fontSize: "0.8rem" }}
                      value={g.status}
                      onChange={(e) => onUpdateGrievance(g.grievance_id, { status: e.target.value })}
                    >
                      {STATUS_OPTIONS.map((opt) => (
                        <option key={opt} value={opt}>
                          {opt}
                        </option>
                      ))}
                    </select>
                  </div>
                </div>

                <div style={{ fontSize: "0.85rem", fontWeight: 600, color: "#1e293b", marginBottom: "6px" }}>
                  {g.subject}
                </div>

                <details style={{ fontSize: "0.82rem", color: "#475569", marginBottom: "10px" }}>
                  <summary style={{ cursor: "pointer", fontWeight: 600 }}>View Full Notice Text</summary>
                  <pre
                    style={{
                      whiteSpace: "pre-wrap",
                      fontFamily: "inherit",
                      background: "#f8fafc",
                      padding: "10px",
                      borderRadius: "8px",
                      border: "1px solid #e2e8f0",
                      marginTop: "6px",
                    }}
                  >
                    {g.body}
                  </pre>
                </details>

                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: "8px" }}>
                  <div style={{ flex: 1, minWidth: "240px" }}>
                    {editingNotesId === g.grievance_id ? (
                      <div style={{ display: "flex", gap: "6px" }}>
                        <input
                          className="input"
                          style={{ padding: "5px 8px", fontSize: "0.8rem" }}
                          value={notesDraft}
                          onChange={(e) => setNotesDraft(e.target.value)}
                          placeholder="Add acknowledgement ID, date sent, or reply notes..."
                        />
                        <button
                          type="button"
                          className="btn-secondary"
                          style={{ padding: "5px 10px", fontSize: "0.78rem" }}
                          onClick={async () => {
                            await onUpdateGrievance(g.grievance_id, { notes: notesDraft });
                            setEditingNotesId("");
                          }}
                        >
                          Save
                        </button>
                      </div>
                    ) : (
                      <div style={{ fontSize: "0.8rem", color: "#475569" }}>
                        <strong>Notes:</strong> {g.notes || "No remarks recorded yet."}{" "}
                        <button
                          type="button"
                          style={{
                            background: "transparent",
                            border: "none",
                            color: "#1a56db",
                            fontWeight: 600,
                            fontSize: "0.78rem",
                            padding: 0,
                          }}
                          onClick={() => {
                            setEditingNotesId(g.grievance_id);
                            setNotesDraft(g.notes || "");
                          }}
                        >
                          Edit Note
                        </button>
                      </div>
                    )}
                  </div>

                  <div style={{ display: "flex", gap: "6px" }}>
                    <button
                      type="button"
                      className="btn-secondary"
                      style={{ padding: "6px 10px", fontSize: "0.78rem" }}
                      onClick={() => handleCopy(g)}
                    >
                      {copiedId === g.grievance_id ? <Check size={14} color="#138808" /> : <Copy size={14} />}
                      {copiedId === g.grievance_id ? "Copied" : "Copy"}
                    </button>
                    <a
                      href={mailtoHref}
                      className="btn-secondary"
                      style={{ padding: "6px 10px", fontSize: "0.78rem", textDecoration: "none" }}
                    >
                      <Mail size={14} />
                      Email
                    </a>
                    <button
                      type="button"
                      className="btn-secondary"
                      style={{ padding: "6px 8px", color: "#b91c1c" }}
                      onClick={() => onDeleteGrievance(g.grievance_id)}
                    >
                      <Trash2 size={14} />
                    </button>
                  </div>
                </div>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}
