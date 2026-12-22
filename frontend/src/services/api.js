const RAW_API_BASE = (import.meta.env.VITE_API_URL || '').trim();
export const API_BASE = RAW_API_BASE.replace(/\/+$/, '');

/**
 * Resolve backend-hosted asset paths (such as /uploads/photo.jpg) against
 * VITE_API_URL when deployed separately from the FastAPI server.
 */
export function resolveAssetUrl(path) {
  if (!path) return '';
  if (/^https?:\/\//i.test(path) || path.startsWith('data:')) return path;
  const normalized = path.startsWith('/') ? path : `/${path}`;
  return `${API_BASE}${normalized}`;
}

async function request(path, options = {}) {
  const url = `${API_BASE}${path}`;
  const headers = { ...(options.headers || {}) };
  if (!(options.body instanceof FormData) && !headers['Content-Type']) {
    headers['Content-Type'] = 'application/json';
  }

  let res;
  try {
    res = await fetch(url, { ...options, headers });
  } catch (err) {
    if (err.name === 'AbortError') throw err;
    throw new Error(
      API_BASE
        ? `Unable to reach the CivicSense AI backend at ${API_BASE}. Check that the server is awake and CORS allows this origin.`
        : 'Unable to reach the CivicSense AI backend server (port 8000). Ensure FastAPI is running.'
    );
  }

  if (!res.ok) {
    let payload = null;
    try {
      payload = await res.json();
    } catch {
      payload = null;
    }
    const detail = payload?.detail;
    const message =
      typeof detail === 'string'
        ? detail
        : detail?.message || `Request failed with status ${res.status}`;
    const err = new Error(message);
    err.status = res.status;
    err.code = detail?.code || null;
    err.setupHint = detail?.setup_hint || null;
    throw err;
  }

  if (res.headers.get('content-type')?.includes('application/json')) {
    return res.json();
  }
  return res.text();
}

export const api = {
  // Health & model
  health: () => request('/api/health'),
  modelStatus: () => request('/api/model/status'),
  warmModel: () => request('/api/model/warm', { method: 'POST' }),

  // Datasets
  listDatasets: () => request('/api/datasets'),
  seedSynthetic: (force = false) =>
    request(`/api/datasets/seed-synthetic?force_regenerate=${force}`, { method: 'POST' }),
  activateDataset: (id) => request(`/api/datasets/${id}/activate`, { method: 'POST' }),
  uploadCsv: (file) => {
    const fd = new FormData();
    fd.append('file', file);
    return request('/api/datasets/upload-csv', { method: 'POST', body: fd });
  },
  previewDataset: (id, params = {}) => {
    const qs = new URLSearchParams(
      Object.entries(params).filter(([, v]) => v !== '' && v !== null && v !== undefined)
    ).toString();
    return request(`/api/datasets/${id}/preview${qs ? `?${qs}` : ''}`);
  },
  datasetExportUrl: (id) => `${API_BASE}/api/datasets/${id}/export`,

  // Complaints
  submitComplaint: (data) =>
    request('/api/complaints', { method: 'POST', body: JSON.stringify(data) }),
  uploadImage: (file) => {
    const fd = new FormData();
    fd.append('file', file);
    return request('/api/complaints/upload-image', { method: 'POST', body: fd });
  },
  getComplaint: (id) => request(`/api/complaints/${encodeURIComponent(id)}`),
  matchComplaint: (id) =>
    request(`/api/complaints/${encodeURIComponent(id)}/match`, { method: 'POST' }),
  listComplaints: (params = {}) => {
    const qs = new URLSearchParams(
      Object.entries(params).filter(([, v]) => v !== '' && v !== null && v !== undefined)
    ).toString();
    return request(`/api/complaints${qs ? `?${qs}` : ''}`);
  },

  // Semantic analysis
  compareSemantics: (data) =>
    request('/api/semantic/compare', { method: 'POST', body: JSON.stringify(data) }),
  embedDataset: () => request('/api/semantic/embed', { method: 'POST' }),
  listDuplicatePairs: (params = {}) => {
    const qs = new URLSearchParams(
      Object.entries(params).filter(([, v]) => v !== '' && v !== null && v !== undefined)
    ).toString();
    return request(`/api/semantic/pairs${qs ? `?${qs}` : ''}`);
  },

  // Clustering & interactive threshold
  runClustering: (data, signal) =>
    request('/api/clusters/run', { method: 'POST', body: JSON.stringify(data), signal }),
  listRuns: () => request('/api/clusters/runs'),
  compareRuns: () => request('/api/clusters/compare'),
  listClusters: (params = {}) => {
    const qs = new URLSearchParams(
      Object.entries(params).filter(([, v]) => v !== '' && v !== null && v !== undefined)
    ).toString();
    return request(`/api/clusters${qs ? `?${qs}` : ''}`);
  },
  getClusterDetail: (clusterId) =>
    request(`/api/clusters/${encodeURIComponent(clusterId)}`),

  // Priority
  getPriorityConfig: () => request('/api/priority/config'),
  updatePriorityConfig: (data) =>
    request('/api/priority/config', { method: 'PUT', body: JSON.stringify(data) }),
  getPriorityClusters: () => request('/api/priority/clusters'),

  // Dashboard & geo
  getDashboardSummary: (params = {}) => {
    const qs = new URLSearchParams(
      Object.entries(params).filter(([, v]) => v !== '' && v !== null && v !== undefined)
    ).toString();
    return request(`/api/dashboard/summary${qs ? `?${qs}` : ''}`);
  },
  getGeoIncidents: (params = {}) => {
    const qs = new URLSearchParams(
      Object.entries(params).filter(([, v]) => v !== '' && v !== null && v !== undefined)
    ).toString();
    return request(`/api/geo/incidents${qs ? `?${qs}` : ''}`);
  },

  // Evaluation
  runEvaluation: (data) =>
    request('/api/evaluation/run', { method: 'POST', body: JSON.stringify(data) }),
  getLatestEvaluation: () => request('/api/evaluation/latest'),
  getEvaluationHistory: () => request('/api/evaluation/history'),

  // Exports
  exportClustersUrl: () => `${API_BASE}/api/exports/clusters.csv`,
  exportPriorityUrl: () => `${API_BASE}/api/exports/priority.csv`,
  exportEvaluationUrl: () => `${API_BASE}/api/exports/evaluation.csv`,
};
