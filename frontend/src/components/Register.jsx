import React, { useEffect, useState, useCallback } from 'react'
import { api } from '../api'
import { CATEGORIES, CATEGORY_LABELS, REVIEW_STATUSES, RISK_LEVELS } from '../constants'
import FindingCard from './FindingCard'

export default function Register({ projectId }) {
  const [findings, setFindings] = useState([])
  const [category, setCategory] = useState('')
  const [reviewStatus, setReviewStatus] = useState('')
  const [riskLevel, setRiskLevel] = useState('')
  const [loading, setLoading] = useState(true)

  const load = useCallback(async () => {
    if (!projectId) return
    setLoading(true)
    const data = await api.listFindings(projectId, {
      category: category || undefined,
      review_status: reviewStatus || undefined,
      risk_level: riskLevel || undefined,
    })
    setFindings(data)
    setLoading(false)
  }, [projectId, category, reviewStatus, riskLevel])

  useEffect(() => { load() }, [load])

  const updateFinding = async (id, patch) => {
    await api.updateFinding(id, patch)
    await load()
  }

  if (!projectId) return <div className="empty-state">Select or create a project first.</div>

  return (
    <div>
      <div className="page-header">
        <div>
          <h1>Requirement Register</h1>
          <div className="subtle">Every extracted item, one table, filterable by category. This is the traceable source of truth once reviewed.</div>
        </div>
      </div>

      <div className="toolbar">
        <select value={category} onChange={(e) => setCategory(e.target.value)}>
          <option value="">All categories</option>
          {CATEGORIES.map((c) => <option key={c} value={c}>{CATEGORY_LABELS[c]}</option>)}
        </select>
        <select value={reviewStatus} onChange={(e) => setReviewStatus(e.target.value)}>
          <option value="">All review states</option>
          {REVIEW_STATUSES.map((s) => <option key={s} value={s}>{s.replace(/_/g, ' ')}</option>)}
        </select>
        <select value={riskLevel} onChange={(e) => setRiskLevel(e.target.value)}>
          <option value="">All risk levels</option>
          {RISK_LEVELS.map((r) => <option key={r} value={r}>{r}</option>)}
        </select>
        <span className="subtle">{findings.length} item{findings.length !== 1 ? 's' : ''}</span>
      </div>

      {loading ? null : findings.length === 0 ? (
        <div className="empty-state">Nothing matches these filters. Either the project is clean or you filtered too hard.</div>
      ) : (
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(360px, 1fr))', gap: 12 }}>
          {findings.map((f) => (
            <FindingCard key={f.id} finding={f} onUpdate={updateFinding} />
          ))}
        </div>
      )}
    </div>
  )
}
