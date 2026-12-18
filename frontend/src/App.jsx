import React, { useEffect, useRef, useState } from "react";
import {
  Bookmark,
  Check,
  Copy,
  Download,
  FileCode2,
  FileClock,
  FileUp,
  Globe,
  Scale,
  Share2,
  ShieldCheck,
  Smartphone,
  Sparkles,
  Upload,
} from "lucide-react";
import { consumePendingSharePayload } from "./shareTarget";
import {
  analyzePrivacy,
  createGrievance,
  deleteGrievance,
  deleteReportById,
  extractManifestFile,
  extractPdfFile,
  fetchCatalog,
  fetchGrievances,
  fetchHealth,
  fetchReportById,
  fetchReports,
  fetchStats,
  resolveSharePayload,
  updateGrievance,
} from "./api";
import { t } from "./i18n";
import ReportWorkspace from "./components/ReportWorkspace";
import InAppAssistant from "./components/InAppAssistant";
import AuditHistoryView from "./components/AuditHistoryView";
import GrievanceTrackerView from "./components/GrievanceTrackerView";

const DEFAULT_LANGUAGES = {
  en: "English",
  hi: "हिन्दी",
  kn: "ಕನ್ನಡ",
  te: "తెలుగు",
  ta: "தமிழ்",
  ml: "മലയാളം",
};

function CivicEmblemSvg() {
  return (
    <svg width="28" height="28" viewBox="0 0 32 32" fill="none" aria-hidden="true">
      <path
        d="M16 3L5 7.5V15.5C5 22.3 9.7 28.4 16 30C22.3 28.4 27 22.3 27 15.5V7.5L16 3Z"
        fill="#0B2447"
        stroke="#FF9933"
        strokeWidth="2"
      />
      <circle cx="16" cy="15.5" r="5.5" stroke="#FFFFFF" strokeWidth="1.6" />
      <circle cx="16" cy="15.5" r="1.6" fill="#138808" />
    </svg>
  );
}

export default function App() {
  // Navigation views: audit | share | history | grievances
  const [activeView, setActiveView] = useState("audit");

  // GIGW Accessibility states
  const [fontScale, setFontScale] = useState(100);
  const [highContrast, setHighContrast] = useState(false);

  const [catalog, setCatalog] = useState({
    app_categories: [
      "General Utility",
      "Payments & Finance",
      "Food Delivery & Mobility",
      "Messaging & Social",
      "Shopping & E-Commerce",
      "Health & Fitness",
      "Education",
      "Photography & Scanner",
      "Navigation & Maps",
      "Dialer & Contacts",
    ],
    permissions: [],
  });
  const [languages, setLanguages] = useState(DEFAULT_LANGUAGES);
  const [geminiEnvReady, setGeminiEnvReady] = useState(false);
  const [stats, setStats] = useState({
    total_audits: 0,
    avg_risk_score: 0,
    high_risk_count: 0,
    active_grievances: 0,
  });

  // Persisted SQLite history & grievances
  const [savedReports, setSavedReports] = useState([]);
  const [grievances, setGrievances] = useState([]);

  // Audit Form state (pure production defaults, no preloaded sample data)
  const [quickUrlInput, setQuickUrlInput] = useState("");
  const [appName, setAppName] = useState("");
  const [appCategory, setAppCategory] = useState("General Utility");
  const [selectedPerms, setSelectedPerms] = useState([]);
  const [policyText, setPolicyText] = useState("");
  const [language, setLanguage] = useState("en");
  const [userName, setUserName] = useState("");
  const [userEmail, setUserEmail] = useState("");

  // Share-to-Sakhi state
  const [shareInput, setShareInput] = useState("");
  const [shareNote, setShareNote] = useState("");
  const [copiedBookmarklet, setCopiedBookmarklet] = useState(false);
  const [installPromptEvent, setInstallPromptEvent] = useState(null);
  const bookmarkletRef = useRef(null);

  // File upload status
  const [pdfStatus, setPdfStatus] = useState("");
  const [manifestStatus, setManifestStatus] = useState("");
  const [fetchUrlStatus, setFetchUrlStatus] = useState("");
  const pdfInputRef = useRef(null);
  const manifestInputRef = useRef(null);

  // Report state
  const [report, setReport] = useState(null);
  const [loading, setLoading] = useState(false);
  const [errorMsg, setErrorMsg] = useState("");

  const originUrl = typeof window !== "undefined" ? window.location.origin : "http://127.0.0.1:5173";
  const bookmarkletCode = `javascript:(function(){var sel=window.getSelection?window.getSelection().toString():'';var payload=sel&&sel.length>30?sel:location.href;window.open('${originUrl}/?share='+encodeURIComponent(payload),'_blank');})();`;

  useEffect(() => {
    document.documentElement.style.fontSize = `${fontScale}%`;
  }, [fontScale]);

  useEffect(() => {
    if (bookmarkletRef.current) {
      bookmarkletRef.current.setAttribute("href", bookmarkletCode);
    }
  }, [activeView, bookmarkletCode]);

  const refreshPersistedData = async () => {
    try {
      const [s, reps, grvs] = await Promise.all([fetchStats(), fetchReports(), fetchGrievances()]);
      setStats(s);
      setSavedReports(reps.reports || []);
      setGrievances(grvs || []);
    } catch {
      // ignore transient errors
    }
  };

  useEffect(() => {
    const onBeforeInstall = (e) => {
      e.preventDefault();
      setInstallPromptEvent(e);
    };
    window.addEventListener("beforeinstallprompt", onBeforeInstall);
    return () => window.removeEventListener("beforeinstallprompt", onBeforeInstall);
  }, []);

  useEffect(() => {
    let cancelled = false;
    async function init() {
      try {
        const [health, cat] = await Promise.all([fetchHealth(), fetchCatalog()]);
        if (cancelled) return;
        if (health?.supported_languages) setLanguages(health.supported_languages);
        setGeminiEnvReady(Boolean(health?.gemini_env_configured));
        setCatalog(cat);
        await refreshPersistedData();

        const params = new URLSearchParams(window.location.search);

        // 1. Handle OS Share Sheet POST handoff (files, links, or text via Service Worker)
        if (params.get("share_target") === "1") {
          setActiveView("share");
          const shared = await consumePendingSharePayload();
          if (shared && !cancelled) {
            if (shared.file) {
              setShareNote(`Received file "${shared.file.name}" from device Share Sheet.`);
              const extracted = await extractPdfFile(shared.file);
              const inferredName =
                shared.title ||
                shared.file.name.replace(/\.(pdf|html|htm|txt|md)$/i, "") ||
                "Shared Document";
              setAppName(inferredName);
              setPolicyText(extracted.cleaned_text);
              await runAnalysis({
                app_name: inferredName,
                app_category: "General Utility",
                permissions: [],
                policy_text: extracted.cleaned_text,
                language,
                entry_point: "share_to_sakhi",
                user_name: "[Your Full Name]",
                user_email: "[Your Registered Email]",
              });
              window.history.replaceState({}, "", "/");
              return;
            }
            const combinedText = [shared.url, shared.text].filter(Boolean).join("\n").trim();
            if (combinedText) {
              setShareInput(combinedText);
              const resolved = await resolveSharePayload(combinedText, shared.title || "");
              await applyResolvedPayload(resolved, "share_to_sakhi");
              window.history.replaceState({}, "", "/");
              return;
            }
          }
        }

        // 2. Handle URL ?share= or ?url= query handoff (Bookmarklet / GET share target)
        const sharedParam = params.get("share") || params.get("url");
        if (sharedParam) {
          setActiveView("share");
          setShareInput(sharedParam);
          const resolved = await resolveSharePayload(sharedParam);
          if (!cancelled) {
            await applyResolvedPayload(resolved, "share_to_sakhi");
          }
        }
      } catch (err) {
        if (!cancelled) {
          setErrorMsg(`Backend connection error: ${err.message}`);
        }
      }
    }
    init();
    return () => {
      cancelled = true;
    };
  }, []);

  const applyResolvedPayload = async (resolved, sourceEntry = "share_to_sakhi") => {
    setAppName(resolved.app_name);
    setAppCategory(resolved.app_category);
    setSelectedPerms(resolved.permissions || []);
    setPolicyText(resolved.policy_text || "");
    setShareNote(resolved.source_note || "");
    await runAnalysis({
      app_name: resolved.app_name,
      app_category: resolved.app_category,
      permissions: resolved.permissions || [],
      policy_text: resolved.policy_text || "",
      language,
      entry_point: sourceEntry,
      user_name: userName.trim() || "[Your Full Name]",
      user_email: userEmail.trim() || "[Your Registered Email]",
    });
  };

  const togglePerm = (permId) => {
    setSelectedPerms((prev) =>
      prev.includes(permId) ? prev.filter((p) => p !== permId) : [...prev, permId]
    );
  };

  const handleQuickUrlFetch = async () => {
    const val = quickUrlInput.trim();
    if (!val) return;
    setErrorMsg("");
    setFetchUrlStatus("Fetching live listing / policy…");
    try {
      const resolved = await resolveSharePayload(val, appName.trim());
      setAppName(resolved.app_name);
      setAppCategory(resolved.app_category);
      if (resolved.permissions?.length > 0) {
        setSelectedPerms(resolved.permissions);
      }
      setPolicyText(resolved.policy_text);
      setFetchUrlStatus(resolved.source_note);
    } catch (err) {
      setFetchUrlStatus("");
      setErrorMsg(err.message);
    }
  };

  const handlePdfUpload = async (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setErrorMsg("");
    setPdfStatus(`Extracting text from ${file.name}…`);
    try {
      const res = await extractPdfFile(file);
      setPolicyText(res.cleaned_text);
      setPdfStatus(
        `Extracted ${res.char_count.toLocaleString()} chars across ${res.page_count} page(s) via ${res.extraction_engine}.`
      );
      if (!appName.trim()) {
        setAppName(file.name.replace(/\.(pdf|html|htm|txt|md)$/i, ""));
      }
    } catch (err) {
      setPdfStatus("");
      setErrorMsg(err.message);
    } finally {
      e.target.value = "";
    }
  };

  const handleManifestUpload = async (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setErrorMsg("");
    setManifestStatus(`Parsing permissions from ${file.name}…`);
    try {
      const res = await extractManifestFile(file);
      if (res.mapped_permissions.length > 0) {
        setSelectedPerms(res.mapped_permissions);
      }
      if (res.package_name && !appName.trim()) {
        setAppName(res.package_name);
      }
      setManifestStatus(
        `Parsed ${res.raw_permissions_found.length} raw permission(s) → mapped ${res.mapped_permissions.length} standard permissions${
          res.package_name ? ` (${res.package_name})` : ""
        }.`
      );
    } catch (err) {
      setManifestStatus("");
      setErrorMsg(err.message);
    } finally {
      e.target.value = "";
    }
  };

  const runAnalysis = async (customPayload = null) => {
    const entryPoint = activeView === "share" ? "share_to_sakhi" : "standalone";
    const payload = customPayload || {
      app_name: appName.trim(),
      app_category: appCategory,
      permissions: selectedPerms,
      policy_text: policyText.trim(),
      language,
      entry_point: entryPoint,
      user_name: userName.trim() || "[Your Full Name]",
      user_email: userEmail.trim() || "[Your Registered Email]",
    };

    if (!payload.app_name || payload.policy_text.length < 20) {
      setErrorMsg("Please provide an application name and at least 20 characters of privacy policy text.");
      return;
    }

    setLoading(true);
    setErrorMsg("");
    try {
      const res = await analyzePrivacy(payload);
      setReport(res);
      await refreshPersistedData();
    } catch (err) {
      setErrorMsg(err.message);
    } finally {
      setLoading(false);
    }
  };

  const handleShareSubmit = async (e) => {
    e.preventDefault();
    if (!shareInput.trim()) return;
    setLoading(true);
    setErrorMsg("");
    try {
      const resolved = await resolveSharePayload(shareInput.trim());
      await applyResolvedPayload(resolved, "share_to_sakhi");
    } catch (err) {
      setErrorMsg(err.message);
      setLoading(false);
    }
  };

  const handleLanguageSwitch = async (newLang) => {
    setLanguage(newLang);
    if (!report) return;
    await runAnalysis({
      app_name: report.app_name,
      app_category: report.app_category,
      permissions: report.permission_analysis.map((p) => p.permission),
      policy_text: policyText || report.extracted_info.key_clauses.join(" "),
      language: newLang,
      entry_point: report.entry_point,
      user_name: userName.trim() || "[Your Full Name]",
      user_email: userEmail.trim() || "[Your Registered Email]",
    });
  };

  const handleOpenSavedReport = async (reportId) => {
    try {
      const item = await fetchReportById(reportId);
      setReport(item.report);
      setAppName(item.report.app_name);
      setAppCategory(item.report.app_category);
      setSelectedPerms(item.permissions || []);
      setPolicyText(item.policy_text || "");
      setActiveView("audit");
    } catch (err) {
      setErrorMsg(err.message);
    }
  };

  const handleDeleteSavedReport = async (reportId) => {
    await deleteReportById(reportId);
    if (report?.report_id === reportId) setReport(null);
    await refreshPersistedData();
  };

  const handleLogGrievance = async (payload) => {
    const created = await createGrievance(payload);
    await refreshPersistedData();
    return created;
  };

  const handleUpdateGrievance = async (gid, patch) => {
    await updateGrievance(gid, patch);
    await refreshPersistedData();
  };

  const handleDeleteGrievance = async (gid) => {
    await deleteGrievance(gid);
    await refreshPersistedData();
  };

  const handleLaunchFromAssistant = (targetAppName, snippetText) => {
    setActiveView("audit");
    if (targetAppName) setAppName(targetAppName);
    if (snippetText) setPolicyText(snippetText);
  };

  const handleInstallPwa = async () => {
    if (!installPromptEvent) return;
    installPromptEvent.prompt();
    await installPromptEvent.userChoice;
    setInstallPromptEvent(null);
  };

  const handleCopyBookmarklet = async () => {
    try {
      await navigator.clipboard.writeText(bookmarkletCode);
      setCopiedBookmarklet(true);
      setTimeout(() => setCopiedBookmarklet(false), 2000);
    } catch {
      setCopiedBookmarklet(false);
    }
  };

  return (
    <div className={`app-shell ${highContrast ? "high-contrast" : ""}`}>
      {/* Civic Tricolor Hairline */}
      <div className="tricolor-bar" aria-hidden="true">
        <div style={{ background: "#ff9933" }} />
        <div style={{ background: "#ffffff" }} />
        <div style={{ background: "#138808" }} />
      </div>

      {/* GIGW Accessibility & Language Utility Bar */}
      <div className="gov-utility-bar">
        <div className="gov-utility-inner">
          <div>
            <span>{t(language, "govBanner")}</span>
            <a href="#main-content" className="skip-link">
              {t(language, "skipToContent")}
            </a>
          </div>

          <div className="a11y-controls">
            <span>Text Size:</span>
            <button
              type="button"
              className="a11y-btn"
              onClick={() => setFontScale((s) => Math.max(85, s - 8))}
            >
              A-
            </button>
            <button type="button" className="a11y-btn" onClick={() => setFontScale(100)}>
              A
            </button>
            <button
              type="button"
              className="a11y-btn"
              onClick={() => setFontScale((s) => Math.min(124, s + 8))}
            >
              A+
            </button>
            <button
              type="button"
              className={`a11y-btn ${highContrast ? "active" : ""}`}
              onClick={() => setHighContrast((v) => !v)}
            >
              High Contrast
            </button>
            <select
              aria-label="Portal Language"
              className="a11y-btn"
              style={{ background: "#0b2447", color: "#fff" }}
              value={language}
              onChange={(e) => handleLanguageSwitch(e.target.value)}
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

      {/* Official Portal Header & Navigation */}
      <header className="topbar">
        <div className="topbar-inner">
          <div className="topbar-row">
            <div className="brand">
              <div className="brand-icon">
                <CivicEmblemSvg />
              </div>
              <div>
                <div className="brand-title">{t(language, "portalTitle")}</div>
                <div className="brand-subtitle">{t(language, "portalSubtitle")}</div>
              </div>
            </div>

            <div className="topbar-actions">
              <span
                className="badge"
                style={{ background: "rgba(19, 136, 8, 0.25)", color: "#bbf7d0" }}
              >
                DPDP Act 2023 Ready
              </span>
              {geminiEnvReady && (
                <span
                  className="badge"
                  style={{ background: "rgba(255, 255, 255, 0.14)", color: "#ffffff" }}
                >
                  <Sparkles size={12} />
                  Gemini AI Active
                </span>
              )}
              {installPromptEvent && (
                <button
                  type="button"
                  className="btn-outline-light"
                  style={{ background: "#ff9933", color: "#0b2447", borderColor: "#ff9933", fontWeight: 700 }}
                  onClick={handleInstallPwa}
                >
                  <Download size={14} />
                  Install App (Phone Share Sheet)
                </button>
              )}
            </div>
          </div>

          <nav className="civic-nav" aria-label="Primary portal navigation">
            <button
              type="button"
              className={`civic-nav-tab ${activeView === "audit" ? "active" : ""}`}
              onClick={() => setActiveView("audit")}
            >
              <Smartphone size={15} />
              {t(language, "navAudit")}
            </button>
            <button
              type="button"
              className={`civic-nav-tab ${activeView === "share" ? "active" : ""}`}
              onClick={() => setActiveView("share")}
            >
              <Share2 size={15} />
              {t(language, "navShare")}
            </button>
            <button
              type="button"
              className={`civic-nav-tab ${activeView === "history" ? "active" : ""}`}
              onClick={() => setActiveView("history")}
            >
              <FileClock size={15} />
              {t(language, "navHistory")} ({savedReports.length})
            </button>
            <button
              type="button"
              className={`civic-nav-tab ${activeView === "grievances" ? "active" : ""}`}
              onClick={() => setActiveView("grievances")}
            >
              <Scale size={15} />
              {t(language, "navGrievances")} ({grievances.length})
            </button>
          </nav>
        </div>
      </header>

      <main id="main-content" className="portal-wrap">
        {/* Live Citizen KPI Strip */}
        <section className="gov-kpi-grid" aria-label="Portal statistics">
          <div className="gov-kpi-card">
            <div className="gov-kpi-label">{t(language, "kpiAudits")}</div>
            <div className="gov-kpi-value">{stats.total_audits}</div>
          </div>
          <div className="gov-kpi-card" style={{ borderLeftColor: "#b91c1c" }}>
            <div className="gov-kpi-label">{t(language, "kpiHighRisk")}</div>
            <div className="gov-kpi-value">{stats.high_risk_count}</div>
          </div>
          <div className="gov-kpi-card" style={{ borderLeftColor: "#ff9933" }}>
            <div className="gov-kpi-label">{t(language, "kpiAvgScore")}</div>
            <div className="gov-kpi-value">{stats.avg_risk_score} / 100</div>
          </div>
          <div className="gov-kpi-card" style={{ borderLeftColor: "#138808" }}>
            <div className="gov-kpi-label">{t(language, "kpiGrievances")}</div>
            <div className="gov-kpi-value">{stats.active_grievances}</div>
          </div>
        </section>

        {activeView === "history" && (
          <AuditHistoryView
            reports={savedReports}
            onOpenReport={handleOpenSavedReport}
            onDeleteReport={handleDeleteSavedReport}
          />
        )}

        {activeView === "grievances" && (
          <GrievanceTrackerView
            grievances={grievances}
            onCreateGrievance={handleLogGrievance}
            onUpdateGrievance={handleUpdateGrievance}
            onDeleteGrievance={handleDeleteGrievance}
          />
        )}

        {(activeView === "audit" || activeView === "share") && (
          <div className="main-container">
            <aside className="card">
              {activeView === "share" ? (
                <div>
                  <div className="section-label">Live URL, Play Store & Share Target</div>
                  <h2 style={{ fontSize: "1.14rem", marginBottom: "6px" }}>
                    Share-to-Sakhi Live Resolver
                  </h2>
                  <p style={{ fontSize: "0.84rem", color: "#475569", margin: "0 0 14px" }}>
                    Paste a <strong>Google Play Store URL</strong>, an{" "}
                    <strong>Android package ID</strong> (e.g. <code>in.gov.umang.negd.g2c</code>,{" "}
                    <code>org.thoughtcrime.securesms</code>), a <strong>privacy policy URL</strong>, or
                    selected policy text to fetch and audit declared practices automatically.
                  </p>

                  <form onSubmit={handleShareSubmit}>
                    <div className="field-group">
                      <label className="field-label">
                        Play Store Link, Package ID, Policy URL, or Selected Text
                      </label>
                      <textarea
                        className="textarea"
                        style={{ minHeight: "120px" }}
                        value={shareInput}
                        onChange={(e) => setShareInput(e.target.value)}
                        placeholder="https://play.google.com/store/apps/details?id=... or https://company.com/privacy"
                      />
                    </div>

                    <button type="submit" className="btn-primary" disabled={loading}>
                      <Share2 size={17} />
                      {loading ? "Fetching Live Policy & Auditing…" : "Fetch & Audit in Sakhi"}
                    </button>
                  </form>

                  {shareNote && (
                    <div className="disclaimer-banner" style={{ marginTop: "12px", marginBottom: 0 }}>
                      <Sparkles size={16} />
                      <span>{shareNote}</span>
                    </div>
                  )}

                  <div
                    className="finding-card"
                    style={{ marginTop: "14px", marginBottom: 0, background: "#eef4ff", borderColor: "#bfdbfe" }}
                  >
                    <div style={{ fontWeight: 700, fontSize: "0.86rem", color: "#0b2447", marginBottom: "4px" }}>
                      Mobile System Share Sheet (WhatsApp / Mail Style)
                    </div>
                    <p style={{ fontSize: "0.78rem", color: "#334155", margin: 0 }}>
                      When installed on Android Chrome/Edge (via <strong>Install App</strong> or menu →{" "}
                      <em>Add to Home screen</em>), <strong>Suraksha Sakhi</strong> registers in your phone’s
                      system Share sheet for <strong>PDF/TXT/HTML files, Play Store links, and selected text</strong>.
                      Sharing any file to Sakhi immediately extracts and audits it without manual copy-paste.
                    </p>
                    {installPromptEvent && (
                      <button
                        type="button"
                        className="btn-primary"
                        style={{ marginTop: "10px", padding: "8px 12px", fontSize: "0.82rem" }}
                        onClick={handleInstallPwa}
                      >
                        <Download size={15} />
                        Install Sakhi on This Device
                      </button>
                    )}
                  </div>

                  {/* Browser Bookmarklet Card (ref-bound href avoids React warning) */}
                  <div
                    className="finding-card"
                    style={{ marginTop: "16px", marginBottom: 0, background: "#f8fafc" }}
                  >
                    <div
                      style={{
                        display: "flex",
                        alignItems: "center",
                        gap: "6px",
                        fontWeight: 700,
                        fontSize: "0.86rem",
                        color: "#0b2447",
                        marginBottom: "6px",
                      }}
                    >
                      <Bookmark size={15} color="#ff9933" />
                      Browser Share-to-Sakhi Bookmarklet
                    </div>
                    <p style={{ fontSize: "0.78rem", color: "#475569", margin: "0 0 10px" }}>
                      Drag the button below to your browser bookmarks bar (or copy the bookmark URL).
                      Clicking it on any privacy policy webpage sends the URL or selected text straight
                      to Suraksha Sakhi:
                    </p>
                    <div style={{ display: "flex", gap: "8px", flexWrap: "wrap" }}>
                      <a
                        ref={bookmarkletRef}
                        href="#bookmarklet"
                        className="btn-secondary"
                        style={{
                          textDecoration: "none",
                          background: "#0b2447",
                          color: "#ffffff",
                          borderColor: "#0b2447",
                        }}
                        onClick={(e) => e.preventDefault()}
                        title="Drag to Bookmarks Bar"
                      >
                        <Share2 size={14} />
                        Send Page to Suraksha Sakhi
                      </a>
                      <button
                        type="button"
                        className="btn-secondary"
                        onClick={handleCopyBookmarklet}
                      >
                        {copiedBookmarklet ? <Check size={14} color="#138808" /> : <Copy size={14} />}
                        {copiedBookmarklet ? "Copied Code" : "Copy Bookmarklet"}
                      </button>
                    </div>
                  </div>
                </div>
              ) : (
                <div>
                  <div className="section-label">Citizen Privacy Audit Intake</div>
                  <h2 style={{ fontSize: "1.14rem", marginBottom: "10px" }}>
                    Audit Application & Declared Policy
                  </h2>

                  {/* Quick Live Import from Play Store or Policy URL */}
                  <div className="field-group">
                    <label className="field-label">
                      <span className="step-badge">STEP 1</span>
                      Application Identity (or Fetch Live from Play Store / Policy URL)
                    </label>
                    <div style={{ display: "flex", gap: "6px", marginBottom: "8px" }}>
                      <input
                        className="input"
                        value={quickUrlInput}
                        onChange={(e) => setQuickUrlInput(e.target.value)}
                        placeholder="Play Store link, package ID, or policy URL"
                      />
                      <button
                        type="button"
                        className="btn-secondary"
                        style={{ whiteSpace: "nowrap" }}
                        onClick={handleQuickUrlFetch}
                      >
                        <Globe size={14} />
                        Fetch
                      </button>
                    </div>
                    {fetchUrlStatus && (
                      <div style={{ fontSize: "0.75rem", color: "#138808", fontWeight: 600, marginBottom: "8px" }}>
                        {fetchUrlStatus}
                      </div>
                    )}
                  </div>

                  <div style={{ display: "grid", gridTemplateColumns: "1.2fr 1fr", gap: "10px" }}>
                    <div className="field-group">
                      <label className="field-label">Application Name</label>
                      <input
                        className="input"
                        value={appName}
                        onChange={(e) => setAppName(e.target.value)}
                        placeholder="Enter app name"
                      />
                    </div>
                    <div className="field-group">
                      <label className="field-label">Category</label>
                      <select
                        className="select"
                        value={appCategory}
                        onChange={(e) => setAppCategory(e.target.value)}
                      >
                        {catalog.app_categories.map((cat) => (
                          <option key={cat} value={cat}>
                            {cat}
                          </option>
                        ))}
                      </select>
                    </div>
                  </div>

                  <div className="field-group">
                    <label className="field-label">
                      <span className="step-badge">STEP 2</span>
                      Requested Permissions ({selectedPerms.length} selected)
                    </label>
                    <div className="upload-zone">
                      <div
                        style={{
                          fontSize: "0.76rem",
                          color: "#475569",
                          display: "flex",
                          alignItems: "center",
                          gap: "6px",
                        }}
                      >
                        <FileCode2 size={15} color="#1a56db" />
                        <span>Import from AndroidManifest.xml or adb dumpsys</span>
                      </div>
                      <input
                        ref={manifestInputRef}
                        type="file"
                        accept=".xml,.txt,text/xml,text/plain"
                        hidden
                        onChange={handleManifestUpload}
                      />
                      <button
                        type="button"
                        className="btn-secondary"
                        style={{ padding: "5px 10px", fontSize: "0.76rem" }}
                        onClick={() => manifestInputRef.current?.click()}
                      >
                        <Upload size={13} />
                        Manifest XML
                      </button>
                    </div>
                    {manifestStatus && (
                      <div style={{ fontSize: "0.75rem", color: "#138808", fontWeight: 600, marginBottom: "6px" }}>
                        {manifestStatus}
                      </div>
                    )}
                    <div className="perm-chips">
                      {catalog.permissions.map((perm) => {
                        const active = selectedPerms.includes(perm.id);
                        return (
                          <button
                            key={perm.id}
                            type="button"
                            className={`perm-chip ${
                              active ? (perm.sensitivity === "high" ? "selected-high" : "selected") : ""
                            }`}
                            onClick={() => togglePerm(perm.id)}
                          >
                            {perm.label}
                          </button>
                        );
                      })}
                    </div>
                  </div>

                  <div className="field-group">
                    <label className="field-label">
                      <span className="step-badge">STEP 3</span>
                      Privacy Policy Document (PDF / HTML / TXT or Paste Text)
                    </label>
                    <div className="upload-zone">
                      <div
                        style={{
                          fontSize: "0.76rem",
                          color: "#475569",
                          display: "flex",
                          alignItems: "center",
                          gap: "6px",
                        }}
                      >
                        <FileUp size={15} color="#1a56db" />
                        <span>Upload .pdf, .html, or .txt policy document</span>
                      </div>
                      <input
                        ref={pdfInputRef}
                        type="file"
                        accept=".pdf,.html,.htm,.txt,.md,application/pdf,text/html,text/plain"
                        hidden
                        onChange={handlePdfUpload}
                      />
                      <button
                        type="button"
                        className="btn-secondary"
                        style={{ padding: "5px 10px", fontSize: "0.76rem" }}
                        onClick={() => pdfInputRef.current?.click()}
                      >
                        <Upload size={13} />
                        Upload Document
                      </button>
                    </div>
                    {pdfStatus && (
                      <div style={{ fontSize: "0.75rem", color: "#138808", fontWeight: 600, marginBottom: "6px" }}>
                        {pdfStatus}
                      </div>
                    )}
                    <textarea
                      className="textarea"
                      value={policyText}
                      onChange={(e) => setPolicyText(e.target.value)}
                      placeholder="Paste the application's privacy policy text here, or upload/fetch it above..."
                    />
                  </div>

                  <details style={{ marginBottom: "14px", fontSize: "0.82rem" }}>
                    <summary style={{ cursor: "pointer", fontWeight: 700, color: "#334155" }}>
                      Citizen Details for DPDP Notice & Grievance Tracker
                    </summary>
                    <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "8px", marginTop: "8px" }}>
                      <input
                        className="input"
                        value={userName}
                        onChange={(e) => setUserName(e.target.value)}
                        placeholder="Your Full Name"
                      />
                      <input
                        className="input"
                        value={userEmail}
                        onChange={(e) => setUserEmail(e.target.value)}
                        placeholder="Your Email Address"
                      />
                    </div>
                  </details>

                  <button
                    type="button"
                    className="btn-primary"
                    disabled={loading}
                    onClick={() => runAnalysis()}
                  >
                    <Sparkles size={17} />
                    {loading ? "Generating Official Audit…" : t(language, "analyzeBtn")}
                  </button>
                </div>
              )}

              {errorMsg && (
                <div
                  style={{
                    marginTop: "12px",
                    padding: "10px 12px",
                    background: "#fee2e2",
                    color: "#991b1b",
                    borderRadius: "6px",
                    fontSize: "0.82rem",
                    fontWeight: 600,
                  }}
                >
                  {errorMsg}
                </div>
              )}
            </aside>

            <section>
              {report ? (
                <ReportWorkspace
                  report={report}
                  languages={languages}
                  onLanguageSwitch={handleLanguageSwitch}
                  isReanalyzing={loading}
                  userName={userName}
                  userEmail={userEmail}
                  onLogGrievance={handleLogGrievance}
                />
              ) : (
                <div className="card empty-state">
                  <ShieldCheck size={46} color="#0b2447" style={{ marginBottom: "10px" }} />
                  <h2 style={{ fontSize: "1.25rem", marginBottom: "8px" }}>
                    Ready to Audit Application Consent & Privacy Practices
                  </h2>
                  <p style={{ color: "#475569", maxWidth: "560px", margin: "0 auto 14px", fontSize: "0.9rem" }}>
                    Fetch a live Google Play Store listing or privacy policy URL in{" "}
                    <strong>Step 1</strong>, upload a real <code>AndroidManifest.xml</code> in{" "}
                    <strong>Step 2</strong>, or upload a <code>.pdf</code> / <code>.html</code>{" "}
                    privacy policy in <strong>Step 3</strong>. Every audit is persisted to{" "}
                    <strong>Audit History</strong> with downloadable PDF reports and DPDP Act 2023
                    grievance tracking.
                  </p>
                </div>
              )}
            </section>
          </div>
        )}
      </main>

      {/* Official Civic Footer */}
      <footer className="gov-footer">
        <div className="gov-footer-inner">
          <div>
            <strong>Suraksha Sakhi</strong> • Digital Consent & DPDP Privacy Risk Auditor
            <div style={{ color: "#94a3b8", marginTop: "2px" }}>
              Reports analyze declared policies & permissions — not verified runtime behaviour.
              Indicative scores are not legal advice.
            </div>
          </div>
          <div style={{ textAlign: "right" }}>
            <div>DPDP Act 2023 Reference • Sections 5, 6, 8(7), 12 & 13</div>
            <div style={{ color: "#94a3b8", marginTop: "2px" }}>
              GIGW Accessibility Controls Active (Font Scaling & High Contrast)
            </div>
          </div>
        </div>
      </footer>

      <InAppAssistant
        activeReport={report}
        language={language}
        onLaunchFullAnalysis={handleLaunchFromAssistant}
      />
    </div>
  );
}
