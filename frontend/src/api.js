const rawEnvBase = (import.meta.env.VITE_API_BASE_URL || "").trim().replace(/\/+$/, "");
const API_BASE = rawEnvBase
  ? rawEnvBase.endsWith("/api")
    ? rawEnvBase
    : `${rawEnvBase}/api`
  : "/api";

function jsonHeaders() {
  return { "Content-Type": "application/json" };
}

async function handleResponse(res) {
  if (!res.ok) {
    let detail = `Request failed (${res.status})`;
    try {
      const err = await res.json();
      if (err?.detail) {
        detail = typeof err.detail === "string" ? err.detail : JSON.stringify(err.detail);
      }
    } catch {
      // ignore json parse failure
    }
    throw new Error(detail);
  }
  return res.json();
}

export async function fetchHealth() {
  const res = await fetch(`${API_BASE}/health`);
  return handleResponse(res);
}

export async function fetchStats() {
  const res = await fetch(`${API_BASE}/stats`);
  return handleResponse(res);
}

export async function fetchCatalog() {
  const res = await fetch(`${API_BASE}/catalog`);
  return handleResponse(res);
}

export async function extractPdfFile(file) {
  const form = new FormData();
  form.append("file", file);
  const res = await fetch(`${API_BASE}/extract-pdf`, {
    method: "POST",
    body: form,
  });
  return handleResponse(res);
}

export async function extractManifestFile(file) {
  const form = new FormData();
  form.append("file", file);
  const res = await fetch(`${API_BASE}/extract-manifest`, {
    method: "POST",
    body: form,
  });
  return handleResponse(res);
}

export async function resolveSharePayload(sharedTextOrUrl, appNameHint = "") {
  const res = await fetch(`${API_BASE}/share/resolve`, {
    method: "POST",
    headers: jsonHeaders(),
    body: JSON.stringify({
      shared_text_or_url: sharedTextOrUrl,
      app_name_hint: appNameHint || null,
    }),
  });
  return handleResponse(res);
}

export async function analyzePrivacy(payload) {
  const res = await fetch(`${API_BASE}/analyze`, {
    method: "POST",
    headers: jsonHeaders(),
    body: JSON.stringify(payload),
  });
  return handleResponse(res);
}

export async function fetchReports() {
  const res = await fetch(`${API_BASE}/reports`);
  return handleResponse(res);
}

export async function fetchReportById(reportId) {
  const res = await fetch(`${API_BASE}/reports/${encodeURIComponent(reportId)}`);
  return handleResponse(res);
}

export async function deleteReportById(reportId) {
  const res = await fetch(`${API_BASE}/reports/${encodeURIComponent(reportId)}`, {
    method: "DELETE",
  });
  return handleResponse(res);
}

export function getReportPdfUrl(reportId) {
  return `${API_BASE}/reports/${encodeURIComponent(reportId)}/pdf`;
}

export async function fetchGrievances() {
  const res = await fetch(`${API_BASE}/grievances`);
  return handleResponse(res);
}

export async function createGrievance(payload) {
  const res = await fetch(`${API_BASE}/grievances`, {
    method: "POST",
    headers: jsonHeaders(),
    body: JSON.stringify(payload),
  });
  return handleResponse(res);
}

export async function updateGrievance(grievanceId, payload) {
  const res = await fetch(`${API_BASE}/grievances/${encodeURIComponent(grievanceId)}`, {
    method: "PATCH",
    headers: jsonHeaders(),
    body: JSON.stringify(payload),
  });
  return handleResponse(res);
}

export async function deleteGrievance(grievanceId) {
  const res = await fetch(`${API_BASE}/grievances/${encodeURIComponent(grievanceId)}`, {
    method: "DELETE",
  });
  return handleResponse(res);
}

export async function askAssistant(payload) {
  const res = await fetch(`${API_BASE}/assistant/ask`, {
    method: "POST",
    headers: jsonHeaders(),
    body: JSON.stringify(payload),
  });
  return handleResponse(res);
}
