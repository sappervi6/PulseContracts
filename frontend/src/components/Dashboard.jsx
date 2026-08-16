import React, { useEffect, useState, useCallback } from 'react'
import { api } from '../api'
import FindingCard from './FindingCard'

const STATS = [
  ['documents_total', 'Documents'],
  ['documents_analyzed', 'Analyzed'],
  ['findings_total', 'Findings'],
  ['obligations_total', 'Obligations'],
  ['risks_total', 'Risk Items'],
  ['scope_exposures_total', 'High/Critical Exposure'],
  ['dependencies_total', 'Dependencies'],
  ['schedule_items_total', 'Schedule Items'],
  ['submittals_total', 'Submittals'],
  ['conflicts_open', 'Open Conflicts'],
  ['review_required', 'Awaiting Review'],
]

export default function Dashboard({ projectId }) {
  const [data, setData] = useState(null)

  const load = useCallback(async () => {
    if (!projectId) return
    setData(await api.getDashboard(projectId))
  }, [projectId])

  useEffect(() => { load() }, [load])

  const updateFinding = async (id, patch) => {
    await api.updateFinding(id, patch)
    await load()
  }

  if (!projectId) return <div className="empty-state">Select or create a project first.</div>
  if (!data) return null

  return (
    <div>
      <div className="page-header">
        <div>
          <h1>Contract Overview</h1>
          <div className="subtle">What the machine found. What still needs a human. In that order of importance.</div>
        </div>
      </div>

      <div className="grid-stats">
        {STATS.map(([key, label]) => (
          <div key={key} className={`stat-card ${(key === 'conflicts_open' || key === 'review_required') && data[key] > 0 ? 'warn' : ''}`}>
            <div className="value">{data[key]}</div>
            <div className="label">{label}</div>
          </div>
        ))}
      </div>

      <h2 style={{ marginTop: 8, marginBottom: 10 }}>Critical Findings</h2>
      {data.critical_findings.length === 0 ? (
        <div className="empty-state">
          {data.documents_total === 0
            ? 'No documents analyzed yet.'
            : 'Nothing critical or pending review right now. Suspicious, but I\'ll allow it.'}
        </div>
      ) : (
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(360px, 1fr))', gap: 12 }}>
          {data.critical_findings.map((f) => (
            <FindingCard key={f.id} finding={f} onUpdate={updateFinding} />
          ))}
        </div>
      )}
    </div>
  )
}
