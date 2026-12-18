import React, { useState } from "react";
import { Bot, Send, ShieldCheck, Sparkles, X, ArrowUpRight } from "lucide-react";
import { askAssistant } from "../api";

export default function InAppAssistant({
  activeReport,
  language,
  onLaunchFullAnalysis,
}) {
  const [isOpen, setIsOpen] = useState(false);
  const [customApp, setCustomApp] = useState("");
  const [customPerms, setCustomPerms] = useState("");
  const [customSnippet, setCustomSnippet] = useState("");
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [messages, setMessages] = useState([
    {
      role: "bot",
      text: "Namaste! I am your user-initiated Suraksha Sakhi Consent Companion. Enter an app name, permissions, or policy clause below, or ask questions about your active audit report.",
    },
  ]);

  const handleSend = async (customText) => {
    const q = (customText ?? input).trim();
    if (!q || loading) return;
    setMessages((prev) => [...prev, { role: "user", text: q }]);
    if (!customText) setInput("");
    setLoading(true);
    try {
      const permsList = activeReport
        ? activeReport.permission_analysis.map((p) => p.label)
        : customPerms
            .split(",")
            .map((s) => s.trim())
            .filter(Boolean);

      const res = await askAssistant({
        question: q,
        language,
        report: activeReport || null,
        context_app_name: activeReport ? activeReport.app_name : customApp.trim() || null,
        context_snippet: activeReport ? null : customSnippet.trim() || null,
        permissions: permsList,
      });
      setMessages((prev) => [
        ...prev,
        {
          role: "bot",
          text: res.answer,
          cited: res.cited_evidence,
          showFullLink: res.link_to_full_analysis_recommended,
          contextApp: customApp.trim(),
          contextPerms: permsList,
          contextSnippet: customSnippet.trim(),
        },
      ]);
    } catch (err) {
      setMessages((prev) => [
        ...prev,
        { role: "bot", text: `Could not reach analysis engine: ${err.message}` },
      ]);
    } finally {
      setLoading(false);
    }
  };

  return (
    <>
      {isOpen && (
        <div className="assistant-drawer" role="dialog" aria-label="In-App Suraksha Sakhi Assistant">
          <div className="assistant-header">
            <div style={{ display: "flex", alignItems: "center", gap: "8px" }}>
              <Bot size={20} color="#ff9933" />
              <div>
                <div style={{ fontWeight: 700, fontSize: "0.92rem" }}>Sakhi Consent Companion</div>
                <div style={{ fontSize: "0.7rem", color: "#cbd5e1" }}>
                  User-initiated • Zero background monitoring
                </div>
              </div>
            </div>
            <button
              type="button"
              onClick={() => setIsOpen(false)}
              style={{ background: "transparent", border: "none", color: "#ffffff" }}
              aria-label="Close assistant"
            >
              <X size={18} />
            </button>
          </div>

          <div
            style={{
              padding: "10px 12px",
              background: "#eef4ff",
              borderBottom: "1px solid #d1d9e6",
              fontSize: "0.78rem",
            }}
          >
            <div
              style={{
                fontWeight: 700,
                color: "#0b2447",
                marginBottom: activeReport ? 0 : "6px",
                display: "flex",
                alignItems: "center",
                gap: "5px",
              }}
            >
              <ShieldCheck size={14} color="#138808" />
              {activeReport
                ? `Active Audit Context: ${activeReport.app_name}`
                : "Permission or Clause Context:"}
            </div>
            {!activeReport && (
              <div style={{ display: "grid", gap: "5px" }}>
                <input
                  className="input"
                  style={{ padding: "5px 8px", fontSize: "0.77rem" }}
                  value={customApp}
                  onChange={(e) => setCustomApp(e.target.value)}
                  placeholder="Application name (optional)"
                />
                <input
                  className="input"
                  style={{ padding: "5px 8px", fontSize: "0.77rem" }}
                  value={customPerms}
                  onChange={(e) => setCustomPerms(e.target.value)}
                  placeholder="Permissions (e.g. READ_CONTACTS, CAMERA)"
                />
                <input
                  className="input"
                  style={{ padding: "5px 8px", fontSize: "0.77rem" }}
                  value={customSnippet}
                  onChange={(e) => setCustomSnippet(e.target.value)}
                  placeholder="Paste a privacy policy clause (optional)"
                />
              </div>
            )}
          </div>

          <div className="assistant-messages">
            {messages.map((m, idx) => (
              <div key={idx} className={`msg-bubble ${m.role === "user" ? "msg-user" : "msg-bot"}`}>
                <div>{m.text}</div>
                {m.cited && m.cited.length > 0 && (
                  <div
                    style={{
                      marginTop: "6px",
                      fontSize: "0.74rem",
                      color: "#475569",
                      borderLeft: "2px solid #1a56db",
                      paddingLeft: "6px",
                    }}
                  >
                    “{m.cited[0]}”
                  </div>
                )}
                {m.showFullLink && !activeReport && (
                  <button
                    type="button"
                    className="btn-secondary"
                    style={{ marginTop: "8px", padding: "5px 9px", fontSize: "0.75rem" }}
                    onClick={() => {
                      onLaunchFullAnalysis(m.contextApp, m.contextSnippet);
                      setIsOpen(false);
                    }}
                  >
                    Open Full Audit Form <ArrowUpRight size={13} />
                  </button>
                )}
              </div>
            ))}
            {loading && <div className="msg-bubble msg-bot">Checking privacy context…</div>}
          </div>

          <div
            style={{
              padding: "8px 12px 4px",
              display: "flex",
              gap: "6px",
              flexWrap: "wrap",
              background: "#fff",
              borderTop: "1px solid #d1d9e6",
            }}
          >
            <button
              type="button"
              className="perm-chip"
              onClick={() => handleSend("Should I tap Allow on this permission prompt?")}
            >
              Safe to tap Allow?
            </button>
            <button
              type="button"
              className="perm-chip"
              onClick={() => handleSend("Who gets my data if I agree?")}
            >
              Who gets my data?
            </button>
          </div>

          <form
            onSubmit={(e) => {
              e.preventDefault();
              handleSend();
            }}
            style={{
              display: "flex",
              gap: "8px",
              padding: "10px 12px",
              background: "#ffffff",
            }}
          >
            <input
              className="input"
              style={{ padding: "8px 10px", fontSize: "0.84rem" }}
              placeholder="Ask Sakhi about this prompt or clause…"
              value={input}
              onChange={(e) => setInput(e.target.value)}
            />
            <button
              type="submit"
              className="btn-primary"
              style={{ width: "auto", padding: "8px 12px" }}
              disabled={loading}
              aria-label="Send question"
            >
              <Send size={15} />
            </button>
          </form>
        </div>
      )}

      <button
        type="button"
        className="assistant-fab"
        onClick={() => setIsOpen((v) => !v)}
        title="Open user-initiated Suraksha Sakhi Consent Companion"
      >
        <Sparkles size={17} color="#ff9933" />
        <span>Sakhi Consent Companion</span>
      </button>
    </>
  );
}
