// api.js -- thin wrapper over fetch. No axios, no extra weight for a
// prototype that talks to one backend on one port.

const BASE = '/api'

async function req(path, opts = {}) {
  const res = await fetch(`${BASE}${path}`, {
    headers: opts.body && !(opts.body instanceof FormData) ? { 'Content-Type': 'application/json' } : undefined,
    ...opts,
  })
  if (!res.ok) {
    let detail = res.statusText
    try {
      const j = await res.json()
      detail = j.detail || detail
    } catch (_) {}
    throw new Error(`${res.status}: ${detail}`)
  }
  if (res.status === 204) return null
  return res.json()
}

export const api = {
  // Projects
  listProjects: () => req('/projects'),
  createProject: (name, description = '') =>
    req('/projects', { method: 'POST', body: JSON.stringify({ name, description }) }),
  deleteProject: (id) => req(`/projects/${id}`, { method: 'DELETE' }),

  // Documents
  listDocuments: (projectId) => req(`/projects/${projectId}/documents`),
  uploadDocument: (projectId, file, meta) => {
    const fd = new FormData()
    fd.append('file', file)
    Object.entries(meta || {}).forEach(([k, v]) => fd.append(k, v))
    return req(`/projects/${projectId}/documents`, { method: 'POST', body: fd })
  },
  getDocument: (id) => req(`/documents/${id}`),
  updateDocument: (id, payload) => req(`/documents/${id}`, { method: 'PATCH', body: JSON.stringify(payload) }),
  deleteDocument: (id) => req(`/documents/${id}`, { method: 'DELETE' }),
  getChunks: (id) => req(`/documents/${id}/chunks`),
  analyzeDocument: (id) => req(`/documents/${id}/analyze`, { method: 'POST' }),

  // Findings
  listFindings: (projectId, params = {}) => {
    const qs = new URLSearchParams(Object.entries(params).filter(([, v]) => v)).toString()
    return req(`/projects/${projectId}/findings${qs ? `?${qs}` : ''}`)
  },
  updateFinding: (id, payload) => req(`/findings/${id}`, { method: 'PATCH', body: JSON.stringify(payload) }),
  deleteFinding: (id) => req(`/findings/${id}`, { method: 'DELETE' }),

  // Conflicts
  listConflicts: (projectId, status) => req(`/projects/${projectId}/conflicts${status ? `?status=${status}` : ''}`),
  updateConflict: (id, payload) => req(`/conflicts/${id}`, { method: 'PATCH', body: JSON.stringify(payload) }),

  // Dashboard
  getDashboard: (projectId) => req(`/projects/${projectId}/dashboard`),

  // Assistant
  getChatHistory: (projectId) => req(`/projects/${projectId}/chat`),
  askAssistant: (projectId, question) =>
    req(`/projects/${projectId}/chat`, { method: 'POST', body: JSON.stringify({ question }) }),
}
