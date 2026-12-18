import React, { useState } from "react";
import { Download, ExternalLink, FileClock, Search, Trash2 } from "lucide-react";
import { getReportPdfUrl } from "../api";

export default function AuditHistoryView({ reports, onOpenReport, onDeleteReport }) {
  const [query, setQuery] = useState("");
  const [tierFilter, setTierFilter] = useState("ALL");

  const filtered = reports.filter((r) => {
    const matchesText =
      r.app_name.toLowerCase().includes(query.toLowerCase()) ||
      r.app_category.toLowerCase().includes(query.toLowerCase()) ||
      r.report_id.toLowerCase().includes(query.toLowerCase());
    const matchesTier = tierFilter === "ALL" || r.risk_tier === tierFilter;
    return matchesText && matchesTier;
  });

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
          <div className="section-label">Persisted Citizen Audit Register</div>
          <h2 style={{ fontSize: "1.25rem", display: "flex", alignItems: "center", gap: "8px" }}>
            <FileClock size={20} color="#0b2447" />
            Saved Privacy Audit History ({reports.length})
          </h2>
        </div>

        <div style={{ display: "flex", gap: "8px", flexWrap: "wrap" }}>
          <div style={{ position: "relative" }}>
            <Search
              size={15}
              style={{ position: "absolute", left: "10px", top: "11px", color: "#64748b" }}
            />
            <input
              className="input"
              style={{ paddingLeft: "32px", width: "220px" }}
              placeholder="Search app or Report ID…"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
            />
          </div>
          <select
            className="select"
            style={{ width: "auto" }}
            value={tierFilter}
            onChange={(e) => setTierFilter(e.target.value)}
          >
            <option value="ALL">All Risk Tiers</option>
            <option value="Critical">Critical</option>
            <option value="High">High</option>
            <option value="Moderate">Moderate</option>
            <option value="Low">Low</option>
          </select>
        </div>
      </div>

      {filtered.length === 0 ? (
        <div className="empty-state" style={{ padding: "32px 16px" }}>
          <p style={{ color: "#475569", margin: 0 }}>
            No saved audit records match your filter. Run an app audit to record it in the database.
          </p>
        </div>
      ) : (
        <div style={{ overflowX: "auto" }}>
          <table className="gov-table">
            <thead>
              <tr>
                <th>Report ID</th>
                <th>Application & Category</th>
                <th>Entry Point</th>
                <th>Indicative Score</th>
                <th>Audited On (UTC)</th>
                <th>Actions</th>
              </tr>
            </thead>
            <tbody>
              {filtered.map((item) => (
                <tr key={item.report_id}>
                  <td>
                    <code style={{ fontSize: "0.78rem", fontWeight: 700 }}>{item.report_id}</code>
                  </td>
                  <td>
                    <div style={{ fontWeight: 700, color: "#0b2447" }}>{item.app_name}</div>
                    <div style={{ fontSize: "0.76rem", color: "#64748b" }}>{item.app_category}</div>
                  </td>
                  <td>
                    <span className="badge badge-info">
                      {item.entry_point.replaceAll("_", " ")}
                    </span>
                  </td>
                  <td>
                    <span
                      className={`badge badge-${item.risk_tier.toLowerCase()}`}
                    >
                      {item.indicative_risk_score}/100 • {item.risk_tier}
                    </span>
                  </td>
                  <td style={{ fontSize: "0.8rem", color: "#475569" }}>
                    {item.created_at.replace("T", " ").replace("+00:00", " UTC")}
                  </td>
                  <td>
                    <div style={{ display: "flex", gap: "6px", flexWrap: "wrap" }}>
                      <button
                        type="button"
                        className="btn-secondary"
                        style={{ padding: "5px 10px", fontSize: "0.78rem" }}
                        onClick={() => onOpenReport(item.report_id)}
                      >
                        <ExternalLink size={13} />
                        Open
                      </button>
                      <a
                        href={getReportPdfUrl(item.report_id)}
                        target="_blank"
                        rel="noreferrer"
                        className="btn-secondary"
                        style={{ padding: "5px 10px", fontSize: "0.78rem", textDecoration: "none" }}
                      >
                        <Download size={13} />
                        PDF
                      </a>
                      <button
                        type="button"
                        className="btn-secondary"
                        style={{ padding: "5px 8px", color: "#b91c1c" }}
                        aria-label={`Delete ${item.report_id}`}
                        onClick={() => onDeleteReport(item.report_id)}
                      >
                        <Trash2 size={13} />
                      </button>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
