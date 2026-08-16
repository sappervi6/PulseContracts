import React, { useState } from 'react'
import { DOC_TYPES, DOC_CLASSIFICATIONS } from '../constants'

export default function UploadModal({ onClose, onUpload }) {
  const [file, setFile] = useState(null)
  const [docType, setDocType] = useState('Unclassified')
  const [classification, setClassification] = useState('Informational')
  const [version, setVersion] = useState('1')
  const [sourceAuthority, setSourceAuthority] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  const submit = async () => {
    if (!file) return
    setBusy(true)
    setError('')
    try {
      await onUpload(file, {
        doc_type: docType,
        classification,
        version,
        source_authority: sourceAuthority || 'Unspecified',
      })
      onClose()
    } catch (e) {
      setError(e.message)
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="modal-backdrop" onClick={onClose}>
      <div className="modal" onClick={(e) => e.stopPropagation()}>
        <h2>Upload Document</h2>
        <p className="subtle" style={{ marginBottom: 14 }}>
          PDF, DOCX, or TXT. Classify it honestly -- the newest upload is not
          automatically authoritative, and neither is your guess.
        </p>
        <div className="field">
          <label>File</label>
          <input type="file" accept=".pdf,.docx,.txt" onChange={(e) => setFile(e.target.files[0])} />
        </div>
        <div className="field">
          <label>Document Type</label>
          <select value={docType} onChange={(e) => setDocType(e.target.value)}>
            {DOC_TYPES.map((t) => <option key={t} value={t}>{t}</option>)}
          </select>
        </div>
        <div className="field">
          <label>Classification</label>
          <select value={classification} onChange={(e) => setClassification(e.target.value)}>
            {DOC_CLASSIFICATIONS.map((c) => <option key={c} value={c}>{c}</option>)}
          </select>
        </div>
        <div className="field">
          <label>Version</label>
          <input value={version} onChange={(e) => setVersion(e.target.value)} />
        </div>
        <div className="field">
          <label>Source Authority (issuing party, optional)</label>
          <input value={sourceAuthority} onChange={(e) => setSourceAuthority(e.target.value)} placeholder="e.g. Architect, Owner, GC" />
        </div>
        {error && <p style={{ color: 'var(--critical)', fontSize: 12 }}>{error}</p>}
        <div className="modal-actions">
          <button className="ghost" onClick={onClose}>Cancel</button>
          <button className="primary" disabled={!file || busy} onClick={submit}>
            {busy ? 'Uploading…' : 'Upload'}
          </button>
        </div>
      </div>
    </div>
  )
}
