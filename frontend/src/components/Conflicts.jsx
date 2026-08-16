import React, { useEffect, useState, useCallback } from 'react'
import { api } from '../api'

export default function Conflicts({ projectId }) {
  const [conflicts, setConflicts] = useState([])
  const [loading, setLoading] = useState(true)

  const load = useCallback(async () => {
    if (!projectId) return
    setLoading(true)
    setConflicts(await api.listConflicts(projectId))
    setLoading(false)
  }, [projectId])

  useEffect(() => { load() }, [load])

  const resolve = async (id, status) => {
    await api.updateConflict(id, { status })
    await load()
  }

  if (!projectId) return <div className="empty-state">Select or create a project first.</div>

  return (
    <div>
      <div className="page-header">
        <div>
          <h1>Conflicts</h1>
          <div className="subtle">
            Contradictions between documents. Contract IQ does not decide which document wins --
            that requires a document hierarchy, and a human to apply it.
          </div>
        </div>
      </div>

      {loading ? null : conflicts.length === 0 ? (
        <div className="empty-state">No conflicts detected. Requires at least two analyzed documents to compare.</div>
      ) : (
        conflicts.map((c) => (
          <div key={c.id} className="card" style={{ marginBottom: 12 }}>
            <div className="frow" style={{ marginBottom: 8 }}>
              <span className="badge high">{c.conflict_type || 'conflict'}</span>
              <span className={`badge ${c.status === 'open' ? 'high' : c.status === 'resolved' ? 'ok' : ''}`}>{c.status}</span>
            </div>
            <div style={{ marginBottom: 10 }}>{c.description}</div>
            <div className="subtle" style={{ marginBottom: 10 }}>{c.resolution_notes}</div>
            {c.status === 'open' && (
              <div className="review-actions">
                <button className="primary" onClick={() => resolve(c.id, 'resolved')}>Mark Resolved</button>
                <button className="ghost" onClick={() => resolve(c.id, 'dismissed')}>Dismiss</button>
              </div>
            )}
          </div>
        ))
      )}
    </div>
  )
}
