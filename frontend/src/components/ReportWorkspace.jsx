import React, { useEffect, useState } from "react";
import {
  AlertTriangle,
  CheckCircle2,
  Download,
  FileText,
  GitBranch,
  Info,
  MessageSquare,
  Scale,
  Send,
  Shield,
  Sparkles,
  Volume2,
  Square,
  ArrowRightLeft,
} from "lucide-react";
import RiskCharts from "./RiskCharts";
import DataSharingMap from "./DataSharingMap";
import DpdpActionsTab from "./DpdpActionsTab";
import { askAssistant, getReportPdfUrl } from "../api";
import { t } from "../i18n";

const TTS_LANG_MAP = {
  en: "en-IN",
  hi: "hi-IN",
  kn: "kn-IN",
  te: "te-IN",
  ta: "ta-IN",
  ml: "ml-IN",
};

const TABS = [
  { id: "permissions", label: "Permissions & Mismatches", icon: Shield },
  { id: "findings", label: "Evidence Findings", icon: FileText },
  { id: "map", label: "Data-Sharing Map", icon: GitBranch },
  { id: "dpdp", label: "DPDP Rights & Notice", icon: Scale },
  { id: "alternatives", label: "Alternative Apps", icon: ArrowRightLeft },
  { id: "qa", label: "Report Q&A", icon: MessageSquare },
];

export default function ReportWorkspace({
  report,
  languages,
  onLanguageSwitch,
  isReanalyzing,
  userName,
  userEmail,
  onLogGrievance,
}) {
  const [activeTab, setActiveTab] = useState("permissions");
  const [speaking, setSpeaking] = useState(false);
  const [qaInput, setQaInput] = useState("");
  const [qaLoading, setQaLoading] = useState(false);
  const [qaHistory, setQaHistory] = useState([]);

  useEffect(() => {
    setQaHistory([]);
    if (window.speechSynthesis) {
      window.speechSynthesis.cancel();
      setSpeaking(false);
    }
  }, [report?.report_id]);

  useEffect(() => {
    return () => {
      if (window.speechSynthesis) {
        window.speechSynthesis.cancel();
      }
    };
  }, []);

  const toggleSpeech = () => {
    if (!window.speechSynthesis || !report?.localized?.tts_script) return;
    if (speaking) {
      window.speechSynthesis.cancel();
      setSpeaking(false);
      return;
    }
    window.speechSynthesis.cancel();
    const utterance = new SpeechSynthesisUtterance(report.localized.tts_script);
    const targetLocale = TTS_LANG_MAP[report.localized.language] || "en-IN";
    utterance.lang = targetLocale;
    const voices = window.speechSynthesis.getVoices();
    const matched =
      voices.find((v) => v.lang.toLowerCase() === targetLocale.toLowerCase()) ||
      voices.find((v) => v.lang.toLowerCase().startsWith(report.localized.language));
    if (matched) utterance.voice = matched;
    utterance.onend = () => setSpeaking(false);
    utterance.onerror = () => setSpeaking(false);
    setSpeaking(true);
    window.speechSynthesis.speak(utterance);
  };

  const handleQaSubmit = async (questionText) => {
    const q = (questionText ?? qaInput).trim();
    if (!q || qaLoading) return;
    setQaHistory((prev) => [...prev, { role: "user", text: q }]);
    if (!questionText) setQaInput("");
    setQaLoading(true);
    try {
      const res = await askAssistant({
        question: q,
        language: report.localized.language,
        report,
      });
      setQaHistory((prev) => [
        ...prev,
        {
          role: "bot",
          text: res.answer,
          cited: res.cited_evidence,
          followups: res.suggested_followups,
          engine: res.engine_mode,
        },
      ]);
    } catch (err) {
      setQaHistory((prev) => [
        ...prev,
        { role: "bot", text: `Error querying assistant: ${err.message}` },
      ]);
    } finally {
      setQaLoading(false);
    }
  };

  return (
    <div>
      {/* Official Citizen Advisory / Scope Banner */}
      <div className="disclaimer-banner">
        <Info size={18} style={{ flexShrink: 0 }} />
        <span>
          <strong>Citizen Advisory & Scope:</strong> {report.disclaimer}
        </span>
      </div>

      {/* Hero Summary + Charts */}
      <div className="report-hero">
        <div
          className="card-navy"
          style={{ display: "flex", flexDirection: "column", justifyContent: "space-between" }}
        >
          <div>
            <div
              style={{
                display: "flex",
                justifyContent: "space-between",
                alignItems: "center",
                gap: "8px",
                flexWrap: "wrap",
                marginBottom: "10px",
              }}
            >
              <span
                className="badge"
                style={{ background: "rgba(255, 153, 51, 0.2)", color: "#ffd8a8" }}
              >
                Audit ID: {report.report_id} • {report.entry_point.replaceAll("_", " ")}
              </span>
              <span
                className="badge"
                style={{ background: "rgba(255,255,255,0.12)", color: "#e2e8f0" }}
              >
                <Sparkles size={12} />
                {report.engine_mode === "gemini_plus_rules"
                  ? `Gemini (${report.gemini_model_used}) + Rule Engine`
                  : "Python NLP + Rule Engine"}
              </span>
            </div>

            <h2 style={{ fontSize: "1.28rem", color: "#ffffff", marginBottom: "8px" }}>
              {report.localized.headline}
            </h2>
            <p style={{ fontSize: "0.9rem", color: "#cbd5e1", margin: "0 0 10px" }}>
              {report.localized.executive_summary}
            </p>
            <div
              style={{
                background: "rgba(255,255,255,0.08)",
                borderLeft: "3px solid #ff9933",
                borderRadius: "0 8px 8px 0",
                padding: "10px 12px",
                fontSize: "0.84rem",
                color: "#f1f5f9",
              }}
            >
              <strong>Recommended Citizen Action:</strong> {report.localized.risk_verdict}
            </div>
          </div>

          <div className="tts-bar">
            <div style={{ display: "flex", alignItems: "center", gap: "8px", flexWrap: "wrap" }}>
              <button
                type="button"
                className="btn-outline-light"
                onClick={toggleSpeech}
                disabled={!window.speechSynthesis}
                title="Listen to localized privacy summary"
              >
                {speaking ? <Square size={14} /> : <Volume2 size={15} />}
                {speaking ? "Stop Voice Reader" : "Listen (TTS)"}
              </button>

              <a
                href={getReportPdfUrl(report.report_id)}
                target="_blank"
                rel="noreferrer"
                className="btn-outline-light"
                style={{
                  textDecoration: "none",
                  background: "#138808",
                  borderColor: "#138808",
                  color: "#ffffff",
                }}
              >
                <Download size={14} />
                {t(report.localized.language, "downloadPdf")}
              </a>
            </div>

            <div style={{ display: "flex", alignItems: "center", gap: "6px" }}>
              <span style={{ fontSize: "0.75rem", color: "#cbd5e1" }}>Language:</span>
              <select
                className="select"
                style={{ width: "auto", padding: "5px 10px", fontSize: "0.8rem" }}
                value={report.localized.language}
                disabled={isReanalyzing}
                onChange={(e) => onLanguageSwitch(e.target.value)}
              >
                {Object.entries(languages).map(([code, label]) => (
                  <option key={code} value={code}>
                    {label}
                  </option>
                ))}
              </select>
            </div>
          </div>
        </div>

        <RiskCharts
          score={report.indicative_risk_score}
          tier={report.risk_tier}
          breakdown={report.score_breakdown}
        />
      </div>

      {/* Tabbed Deep-Dive Workspace */}
      <div className="card">
        <div className="tab-bar" role="tablist">
          {TABS.map((tab) => {
            const Icon = tab.icon;
            return (
              <button
                key={tab.id}
                type="button"
                role="tab"
                aria-selected={activeTab === tab.id}
                className={`tab-btn ${activeTab === tab.id ? "active" : ""}`}
                onClick={() => setActiveTab(tab.id)}
              >
                <Icon size={15} />
                {tab.label}
              </button>
            );
          })}
        </div>

        {activeTab === "permissions" && (
          <div>
            <div style={{ fontSize: "0.85rem", color: "#475569", marginBottom: "14px" }}>
              Cross-checking <strong>{report.permission_analysis.length} requested permissions</strong>{" "}
              against <strong>{report.app_category}</strong> expectations and declared policy clauses.
            </div>
            {report.permission_analysis.length === 0 ? (
              <div className="finding-card">No device permissions were selected for this audit.</div>
            ) : (
              report.permission_analysis.map((perm) => (
                <div key={perm.permission} className="finding-card">
                  <div
                    style={{
                      display: "flex",
                      justifyContent: "space-between",
                      alignItems: "center",
                      gap: "10px",
                      flexWrap: "wrap",
                    }}
                  >
                    <div>
                      <strong style={{ fontSize: "0.95rem" }}>{perm.label}</strong>{" "}
                      <code style={{ fontSize: "0.75rem", color: "#64748b" }}>{perm.permission}</code>
                    </div>
                    <span className={`badge badge-${perm.status}`}>{perm.status.toUpperCase()}</span>
                  </div>
                  <p style={{ margin: "8px 0 6px", fontSize: "0.86rem", color: "#334155" }}>
                    {perm.reason}
                  </p>
                  {perm.policy_evidence_quote && (
                    <div className="quote-box">Policy Evidence: “{perm.policy_evidence_quote}”</div>
                  )}
                  <div style={{ marginTop: "8px", fontSize: "0.8rem", color: "#475569" }}>
                    <strong>Revoke Path:</strong>{" "}
                    {perm.revocation_tip.replace("[App Name]", report.app_name)}
                  </div>
                </div>
              ))
            )}
          </div>
        )}

        {activeTab === "findings" && (
          <div>
            <div
              style={{
                display: "grid",
                gridTemplateColumns: "repeat(auto-fit, minmax(180px, 1fr))",
                gap: "10px",
                marginBottom: "16px",
                padding: "12px",
                background: "#f8fafc",
                borderRadius: "10px",
                border: "1px solid #d1d9e6",
              }}
            >
              <div>
                <div style={{ fontSize: "0.72rem", color: "#64748b", fontWeight: 700 }}>
                  POLICY LENGTH
                </div>
                <div style={{ fontWeight: 700, fontSize: "0.92rem" }}>
                  {report.extracted_info.word_count} words ({report.extracted_info.sentence_count}{" "}
                  clauses)
                </div>
              </div>
              <div>
                <div style={{ fontSize: "0.72rem", color: "#64748b", fontWeight: 700 }}>
                  READABILITY
                </div>
                <div style={{ fontWeight: 700, fontSize: "0.92rem" }}>
                  {report.extracted_info.readability_grade}
                </div>
              </div>
              <div>
                <div style={{ fontSize: "0.72rem", color: "#64748b", fontWeight: 700 }}>
                  THIRD PARTIES DETECTED
                </div>
                <div style={{ fontWeight: 700, fontSize: "0.92rem" }}>
                  {report.extracted_info.third_party_sharing.length || "None detected"}
                </div>
              </div>
              <div>
                <div style={{ fontSize: "0.72rem", color: "#64748b", fontWeight: 700 }}>
                  RIGHTS MENTIONED
                </div>
                <div style={{ fontWeight: 700, fontSize: "0.92rem" }}>
                  {report.extracted_info.user_rights_mentioned.length || "None detected"}
                </div>
              </div>
            </div>

            {report.findings.map((f) => (
              <div key={f.id} className="finding-card">
                <div
                  style={{
                    display: "flex",
                    justifyContent: "space-between",
                    alignItems: "center",
                    gap: "8px",
                    flexWrap: "wrap",
                  }}
                >
                  <div style={{ display: "flex", alignItems: "center", gap: "8px" }}>
                    {f.severity === "high" ? (
                      <AlertTriangle size={17} color="#b91c1c" />
                    ) : f.severity === "low" ? (
                      <CheckCircle2 size={17} color="#138808" />
                    ) : (
                      <Info size={17} color="#b45309" />
                    )}
                    <strong style={{ fontSize: "0.95rem" }}>{f.title}</strong>
                  </div>
                  <div style={{ display: "flex", gap: "6px" }}>
                    <span className="badge badge-info">{f.category}</span>
                    <span className={`badge badge-${f.severity}`}>{f.severity.toUpperCase()}</span>
                  </div>
                </div>
                <p style={{ margin: "8px 0 6px", fontSize: "0.86rem", color: "#334155" }}>
                  {f.summary}
                </p>
                {f.policy_quote && <div className="quote-box">Verbatim Quote: “{f.policy_quote}”</div>}
                <div style={{ marginTop: "8px", fontSize: "0.82rem", color: "#0b2447" }}>
                  <strong>Recommended Action:</strong> {f.recommendation}
                </div>
              </div>
            ))}
          </div>
        )}

        {activeTab === "map" && <DataSharingMap graph={report.data_sharing_graph} />}

        {activeTab === "dpdp" && (
          <DpdpActionsTab
            dpdpActions={report.dpdp_actions}
            appName={report.app_name}
            reportId={report.report_id}
            userName={userName}
            userEmail={userEmail}
            onLogGrievance={onLogGrievance}
          />
        )}

        {activeTab === "alternatives" && (
          <div>
            <div className="disclaimer-banner" style={{ marginBottom: "14px" }}>
              <Info size={16} />
              <span>
                Alternatives are compared on declared privacy practices and lighter permission
                footprints. <strong>No app is claimed to be completely safe.</strong>
              </span>
            </div>
            <div
              style={{
                display: "grid",
                gridTemplateColumns: "repeat(auto-fit, minmax(260px, 1fr))",
                gap: "14px",
              }}
            >
              {report.alternatives.map((alt, idx) => (
                <div key={idx} className="finding-card" style={{ marginBottom: 0 }}>
                  <div
                    style={{
                      display: "flex",
                      justifyContent: "space-between",
                      alignItems: "start",
                      gap: "8px",
                    }}
                  >
                    <h4 style={{ fontSize: "0.98rem", color: "#0b2447" }}>{alt.name}</h4>
                    <span className="badge badge-low">Score: {alt.indicative_score}/100</span>
                  </div>
                  <p style={{ fontSize: "0.84rem", color: "#475569", margin: "8px 0" }}>
                    {alt.comparison_note}
                  </p>
                  <ul
                    style={{
                      margin: 0,
                      paddingLeft: "18px",
                      fontSize: "0.82rem",
                      color: "#334155",
                      display: "grid",
                      gap: "4px",
                    }}
                  >
                    {alt.highlights.map((h, i) => (
                      <li key={i}>{h}</li>
                    ))}
                  </ul>
                  <div style={{ marginTop: "10px", fontSize: "0.73rem", color: "#64748b" }}>
                    {alt.disclaimer}
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}

        {activeTab === "qa" && (
          <div>
            <div style={{ fontSize: "0.85rem", color: "#475569", marginBottom: "12px" }}>
              Ask follow-up questions about <strong>{report.app_name}</strong>’s permissions, sharing
              partners, or DPDP Act 2023 rights.
            </div>
            <div style={{ display: "flex", gap: "8px", flexWrap: "wrap", marginBottom: "12px" }}>
              {[
                "Which permissions are mismatched or excessive?",
                "Who does this app share data with?",
                "How long is my data retained and how do I erase it?",
                "What are more transparent alternatives?",
              ].map((preset) => (
                <button
                  key={preset}
                  type="button"
                  className="perm-chip"
                  onClick={() => handleQaSubmit(preset)}
                >
                  {preset}
                </button>
              ))}
            </div>

            <div
              style={{
                border: "1px solid #d1d9e6",
                borderRadius: "10px",
                padding: "14px",
                minHeight: "200px",
                maxHeight: "340px",
                overflowY: "auto",
                background: "#f8fafc",
                display: "flex",
                flexDirection: "column",
                gap: "10px",
                marginBottom: "12px",
              }}
            >
              {qaHistory.length === 0 ? (
                <div style={{ color: "#64748b", fontSize: "0.85rem", margin: "auto" }}>
                  Select a prompt above or ask your own question below.
                </div>
              ) : (
                qaHistory.map((item, idx) => (
                  <div
                    key={idx}
                    className={`msg-bubble ${item.role === "user" ? "msg-user" : "msg-bot"}`}
                  >
                    <div>{item.text}</div>
                    {item.cited && item.cited.length > 0 && (
                      <div className="quote-box" style={{ marginTop: "8px" }}>
                        Evidence: “{item.cited[0]}”
                      </div>
                    )}
                    {item.followups && item.followups.length > 0 && (
                      <div style={{ display: "flex", gap: "6px", flexWrap: "wrap", marginTop: "8px" }}>
                        {item.followups.map((fq, fIdx) => (
                          <button
                            key={fIdx}
                            type="button"
                            className="perm-chip"
                            style={{ fontSize: "0.72rem", padding: "3px 8px" }}
                            onClick={() => handleQaSubmit(fq)}
                          >
                            {fq}
                          </button>
                        ))}
                      </div>
                    )}
                  </div>
                ))
              )}
              {qaLoading && <div className="msg-bubble msg-bot">Analyzing report evidence…</div>}
            </div>

            <form
              onSubmit={(e) => {
                e.preventDefault();
                handleQaSubmit();
              }}
              style={{ display: "flex", gap: "10px" }}
            >
              <input
                className="input"
                placeholder={`Ask anything about ${report.app_name}'s privacy practices…`}
                value={qaInput}
                onChange={(e) => setQaInput(e.target.value)}
              />
              <button
                type="submit"
                className="btn-primary"
                style={{ width: "auto", padding: "10px 18px" }}
                disabled={qaLoading}
              >
                <Send size={15} />
                Ask
              </button>
            </form>
          </div>
        )}
      </div>
    </div>
  );
}
