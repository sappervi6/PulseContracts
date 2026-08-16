import React, { useState } from 'react'
import { CATEGORY_LABELS, LINKED_RECORD_TYPES } from '../constants'

function riskBadgeClass(level) {
  if (['critical', 'high', 'medium', 'low'].includes(level)) return level
  return ''
}

function statusBadgeClass(status) {
  if (status === 'accepted') return 'ok'
  if (status === 'rejected') return 'critical'
  if (status === 'human_review_required' || status === 'needs_clarification') return 'high'
  return 'accent2'
}

export default function FindingCard({ finding, onUpdate, onJumpToSource, expanded = false }) {
  const [open, setOpen] = useState(expanded)
  const [notes, setNotes] = useState(finding.reviewer_notes || '')
  const [busy, setBusy] = useState(false)

  const act = async (patch) => {
    setBusy(true)
    try {
      await onUpdate(finding.id, patch)
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="finding-card">
      <div onClick={() => setOpen(!open)}>
        <div className="ftitle">{finding.title}</div>
        <div className="frow" style={{ marginBottom: 6 }}>
          <span className="badge accent2">{CATEGORY_LABELS[finding.category] || finding.category}</span>
          {finding.contractual_classification && <span className="badge">{finding.contractual_classification}</span>}
          {finding.scope_classification && <span className="badge">{finding.scope_classification}</span>}
          {finding.risk_level && <span className={`badge ${riskBadgeClass(finding.risk_level)}`}>{finding.risk_level} risk</span>}
          <span className={`badge ${statusBadgeClass(finding.review_status)}`}>{finding.review_status.replace(/_/g, ' ')}</span>
          {finding.is_ambiguous && <span className="badge high">ambiguous</span>}
          {finding.is_missing_info && <span className="badge high">info missing</span>}
        </div>
        {open && <div className="fdesc">{finding.description || '(no description extracted)'}</div>}
      </div>

      {open && (
        <>
          <div style={{ fontSize: 11, color: 'var(--text-dim)', marginBottom: 6 }}>
            <div><strong>Responsible:</strong> {finding.responsible_party || 'Unclear'}</div>
            {finding.trigger && <div><strong>Trigger:</strong> {finding.trigger}</div>}
            {finding.deadline && <div><strong>Deadline/Duration:</strong> {finding.deadline}</div>}
            {finding.prerequisite && <div><strong>Prerequisite:</strong> {finding.prerequisite}</div>}
            {finding.consequence && <div><strong>Consequence:</strong> {finding.consequence}</div>}
            {finding.acceptance_criteria && <div><strong>Acceptance:</strong> {finding.acceptance_criteria}</div>}
          </div>

          <div
            style={{
              fontFamily: 'var(--font-mono)', fontSize: 11, color: 'var(--text-muted)',
              background: 'var(--bg-1)', border: '1px solid var(--border-soft)', borderRadius: 4,
              padding: '6px 8px', marginBottom: 8, cursor: onJumpToSource ? 'pointer' : 'default',
            }}
            onClick={() => onJumpToSource && onJumpToSource(finding)}
            title={onJumpToSource ? 'Jump to source in document viewer' : ''}
          >
            Source: p.{finding.source_page || '?'} {finding.source_section ? `§${finding.source_section}` : ''}
            {' '}(confidence {(finding.confidence * 100).toFixed(0)}%)
            <div style={{ marginTop: 3, fontStyle: 'italic' }}>&ldquo;{finding.source_text}&rdquo;</div>
          </div>

          <div className="review-actions">
            <button disabled={busy} className="primary" onClick={() => act({ review_status: 'accepted' })}>Accept</button>
            <button disabled={busy} className="danger" onClick={() => act({ review_status: 'rejected' })}>Reject</button>
            <button disabled={busy} className="ghost" onClick={() => act({ review_status: 'needs_clarification' })}>Flag for Clarification</button>
            <button disabled={busy} className="ghost" onClick={() => act({ review_status: 'human_review_required' })}>Needs Review</button>
          </div>

          <div className="review-actions">
            {LINKED_RECORD_TYPES.map((t) => (
              <button
                key={t}
                disabled={busy}
                className="ghost"
                style={{ borderColor: finding.linked_record_type === t ? 'var(--accent-2)' : undefined }}
                onClick={() => act({ linked_record_type: t })}
              >
                Create {t}
              </button>
            ))}
          </div>

          <div className="field" style={{ marginTop: 8 }}>
            <textarea
              rows={2}
              placeholder="Reviewer notes…"
              value={notes}
              onChange={(e) => setNotes(e.target.value)}
              onBlur={() => notes !== finding.reviewer_notes && act({ reviewer_notes: notes })}
            />
          </div>
        </>
      )}
    </div>
  )
}
