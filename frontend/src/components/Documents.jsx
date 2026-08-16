import React, { useEffect, useState, useCallback } from 'react'
import { api } from '../api'
import UploadModal from './UploadModal'

function StatusPill({ status }) {
  const cls = status === 'analyzing' || status === 'queued' ? 'analyzing'
    : status?.startsWith('analyzed') ? 'analyzed'
    : status === 'error' ? 'error' : ''
  return <span className={`status-pill ${cls}`}>{status}</span>
}

export default function Documents({ projectId, onOpenInWorkspace }) {
  const [docs, setDocs] = useState([])
  const [showUpload, setShowUpload] = useState(false)
  const [loading, setLoading] = useState(true)

  const load = useCallback(async () => {
    if (!projectId) return
    const data = await api.listDocuments(projectId)
    setDocs(data)
    setLoading(false)
  }, [projectId])

  useEffect(() => { load() }, [load])

  useEffect(() => {
    const anyActive = docs.some((d) => ['analyzing', 'queued'].includes(d.analysis_status))
    if (!anyActive) return
    const t = setInterval(load, 2500)
    return () => clearInterval(t)
  }, [docs, load])

  const upload = async (file, meta) => {
    await api.uploadDocument(projectId, file, meta)
    await load()
  }

  const analyze = async (docId) => {
    await api.analyzeDocument(docId)
    await load()
  }

  const remove = async (docId) => {
    if (!confirm('Delete this document and everything extracted from it? This cannot be undone.')) return
    await api.deleteDocument(docId)
    await load()
  }

  if (!projectId) return <div className="empty-state">Select or create a project first.</div>

  return (
    <div>
      <div className="page-header">
        <div>
          <h1>Documents</h1>
          <div className="subtle">The document library. Nothing here until you upload something.</div>
        </div>
        <button className="primary" onClick={() => setShowUpload(true)}>+ Upload Document</button>
      </div>

      {loading ? null : docs.length === 0 ? (
        <div className="empty-state">No documents yet. This app does not fabricate data -- upload a contract or spec to begin.</div>
      ) : (
        <table>
          <thead>
            <tr>
              <th>Document</th><th>Type</th><th>Classification</th><th>Version</th>
              <th>Authority</th><th>Pages</th><th>Uploaded</th><th>Analysis</th><th></th>
            </tr>
          </thead>
          <tbody>
            {docs.map((d) => (
              <tr key={d.id}>
                <td>
                  <a style={{ color: 'var(--accent-2)', cursor: 'pointer' }} onClick={() => onOpenInWorkspace(d.id)}>
                    {d.filename}
                  </a>
                  {d.error_message && <div style={{ color: 'var(--critical)', fontSize: 10.5 }}>{d.error_message}</div>}
                </td>
                <td>{d.doc_type}</td>
                <td><span className="badge">{d.classification}</span></td>
                <td>{d.version}</td>
                <td>{d.source_authority}</td>
                <td>{d.page_count || '—'}</td>
                <td>{new Date(d.upload_date).toLocaleDateString()}</td>
                <td><StatusPill status={d.analysis_status} /></td>
                <td>
                  <button
                    className="ghost"
                    disabled={['analyzing', 'queued'].includes(d.analysis_status)}
                    onClick={() => analyze(d.id)}
                  >
                    {d.analysis_status === 'not_started' ? 'Analyze' : 'Re-analyze'}
                  </button>
                  <button className="ghost" onClick={() => remove(d.id)} style={{ marginLeft: 6 }}>Delete</button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      )}

      {showUpload && <UploadModal onClose={() => setShowUpload(false)} onUpload={upload} />}
    </div>
  )
}
