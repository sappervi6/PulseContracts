import React, { useEffect, useState, useCallback, useRef } from 'react'
import { api } from '../api'
import { CATEGORIES, CATEGORY_LABELS } from '../constants'
import FindingCard from './FindingCard'

export default function Workspace({ projectId, initialDocId }) {
  const [docs, setDocs] = useState([])
  const [activeDocId, setActiveDocId] = useState(initialDocId || null)
  const [chunks, setChunks] = useState([])
  const [findings, setFindings] = useState([])
  const [categoryFilter, setCategoryFilter] = useState('')
  const [highlightPage, setHighlightPage] = useState(null)
  const pageRefs = useRef({})

  const loadDocs = useCallback(async () => {
    if (!projectId) return
    const data = await api.listDocuments(projectId)
    setDocs(data)
    if (!activeDocId && data.length) setActiveDocId(data[0].id)
  }, [projectId, activeDocId])

  useEffect(() => { loadDocs() }, [loadDocs])
  useEffect(() => { if (initialDocId) setActiveDocId(initialDocId) }, [initialDocId])

  const loadDetail = useCallback(async () => {
    if (!activeDocId) return
    const [c, f] = await Promise.all([
      api.getChunks(activeDocId),
      api.listFindings(projectId, { document_id: activeDocId, category: categoryFilter || undefined }),
    ])
    setChunks(c)
    setFindings(f)
  }, [activeDocId, projectId, categoryFilter])

  useEffect(() => { loadDetail() }, [loadDetail])

  const updateFinding = async (id, patch) => {
    await api.updateFinding(id, patch)
    await loadDetail()
  }

  const jumpToSource = (finding) => {
    const pageStr = (finding.source_page || '').split('-')[0]
    const pageNum = parseInt(pageStr, 10)
    setHighlightPage(pageNum)
    const el = pageRefs.current[pageNum]
    if (el) el.scrollIntoView({ behavior: 'smooth', block: 'center' })
  }

  const activeDoc = docs.find((d) => d.id === activeDocId)

  if (!projectId) return <div className="empty-state">Select or create a project first.</div>

  return (
    <div>
      <div className="page-header">
        <div>
          <h1>Contract Analysis</h1>
          <div className="subtle">Source on the left. Structured findings on the right. Click a finding to jump to its receipt.</div>
        </div>
      </div>

      <div className="workspace-grid">
        <div className="ws-col docs">
          <div style={{ fontSize: 10, color: 'var(--text-dim)', textTransform: 'uppercase', marginBottom: 8 }}>Documents</div>
          {docs.map((d) => (
            <div key={d.id} className={`doc-item ${d.id === activeDocId ? 'active' : ''}`} onClick={() => setActiveDocId(d.id)}>
              <div className="fname">{d.filename}</div>
              <div className="fmeta">{d.doc_type} · {d.analysis_status}</div>
            </div>
          ))}
          {docs.length === 0 && <div className="subtle">No documents uploaded.</div>}
        </div>

        <div className="ws-col viewer">
          {!activeDoc ? (
            <div className="empty-state">No document selected.</div>
          ) : chunks.length === 0 ? (
            <div className="empty-state">
              {activeDoc.analysis_status === 'not_started'
                ? 'Not analyzed yet. Go to Documents and click Analyze.'
                : 'No extracted text available.'}
            </div>
          ) : (
            chunks.map((c) => (
              <div
                key={c.id}
                ref={(el) => (pageRefs.current[c.page_number] = el)}
                className={`page-block ${highlightPage === c.page_number ? 'highlighted' : ''}`}
              >
                <span className="page-tag">PAGE {c.page_number}{c.section ? ` · §${c.section}` : ''}</span>
                {c.text || '(no extractable text on this page)'}
              </div>
            ))
          )}
        </div>

        <div className="ws-col findings">
          <div className="toolbar">
            <select value={categoryFilter} onChange={(e) => setCategoryFilter(e.target.value)}>
              <option value="">All categories</option>
              {CATEGORIES.map((c) => <option key={c} value={c}>{CATEGORY_LABELS[c]}</option>)}
            </select>
          </div>
          {findings.length === 0 ? (
            <div className="empty-state">No findings{categoryFilter ? ` in ${CATEGORY_LABELS[categoryFilter]}` : ''} for this document.</div>
          ) : (
            findings.map((f) => (
              <FindingCard key={f.id} finding={f} onUpdate={updateFinding} onJumpToSource={jumpToSource} />
            ))
          )}
        </div>
      </div>
    </div>
  )
}
