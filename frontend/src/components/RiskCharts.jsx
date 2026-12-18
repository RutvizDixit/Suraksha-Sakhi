import React from "react";
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  ResponsiveContainer,
  Cell,
  RadialBarChart,
  RadialBar,
  PolarAngleAxis,
} from "recharts";

function getScoreColor(score) {
  if (score >= 75) return "#dc2626";
  if (score >= 55) return "#ea580c";
  if (score >= 32) return "#d97706";
  return "#059669";
}

export default function RiskCharts({ score, tier, breakdown }) {
  const gaugeData = [{ name: "Risk", value: score, fill: getScoreColor(score) }];

  const breakdownData = [
    { name: "Permissions", value: breakdown.permission_risk },
    { name: "Data Sharing", value: breakdown.data_sharing_risk },
    { name: "Retention", value: breakdown.retention_transparency_risk },
    { name: "DPDP Gaps", value: breakdown.dpdp_readiness_risk },
  ];

  return (
    <div style={{ display: "grid", gap: "12px" }}>
      <div
        style={{
          background: "#ffffff",
          border: "1px solid #e2e8f0",
          borderRadius: "14px",
          padding: "14px",
          display: "flex",
          alignItems: "center",
          gap: "12px",
        }}
      >
        <div style={{ width: 132, height: 120, position: "relative", flexShrink: 0 }}>
          <ResponsiveContainer width="100%" height="100%">
            <RadialBarChart
              cx="50%"
              cy="55%"
              innerRadius="68%"
              outerRadius="100%"
              barSize={14}
              data={gaugeData}
              startAngle={210}
              endAngle={-30}
            >
              <PolarAngleAxis type="number" domain={[0, 100]} angleAxisId={0} tick={false} />
              <RadialBar background={{ fill: "#e2e8f0" }} dataKey="value" cornerRadius={8} />
            </RadialBarChart>
          </ResponsiveContainer>
          <div
            style={{
              position: "absolute",
              inset: 0,
              display: "flex",
              flexDirection: "column",
              alignItems: "center",
              justifyContent: "center",
              paddingTop: "6px",
            }}
          >
            <span style={{ fontSize: "1.6rem", fontWeight: 800, color: getScoreColor(score), lineHeight: 1 }}>
              {score}
            </span>
            <span style={{ fontSize: "0.7rem", color: "#64748b", fontWeight: 600 }}>/ 100</span>
          </div>
        </div>
        <div>
          <div style={{ fontSize: "0.74rem", fontWeight: 700, textTransform: "uppercase", color: "#64748b" }}>
            Indicative Risk Tier
          </div>
          <div style={{ fontSize: "1.25rem", fontWeight: 800, color: getScoreColor(score), margin: "2px 0 4px" }}>
            {tier} Risk
          </div>
          <div style={{ fontSize: "0.78rem", color: "#475569" }}>
            Weighted across permission alignment, third-party sharing, retention clarity, and DPDP readiness.
          </div>
        </div>
      </div>

      <div
        style={{
          background: "#ffffff",
          border: "1px solid #e2e8f0",
          borderRadius: "14px",
          padding: "14px",
        }}
      >
        <div style={{ fontSize: "0.82rem", fontWeight: 700, marginBottom: "8px", color: "#0b193d" }}>
          Risk Sub-Score Breakdown
        </div>
        <div style={{ width: "100%", height: 150 }}>
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={breakdownData} layout="vertical" margin={{ top: 0, right: 16, left: 6, bottom: 0 }}>
              <XAxis type="number" domain={[0, 100]} hide />
              <YAxis type="category" dataKey="name" width={90} tick={{ fontSize: 12, fill: "#334155" }} />
              <Tooltip formatter={(val) => [`${val} / 100`, "Risk"]} />
              <Bar dataKey="value" radius={[0, 6, 6, 0]} barSize={16}>
                {breakdownData.map((entry, idx) => (
                  <Cell key={idx} fill={getScoreColor(entry.value)} />
                ))}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>
    </div>
  );
}
