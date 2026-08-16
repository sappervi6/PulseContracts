import React, { useState } from 'react'

export default function NewProjectModal({ onClose, onCreate }) {
  const [name, setName] = useState('')
  const [description, setDescription] = useState('')
  const [busy, setBusy] = useState(false)

  const submit = async () => {
    if (!name.trim()) return
    setBusy(true)
    try {
      await onCreate(name.trim(), description.trim())
      onClose()
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="modal-backdrop" onClick={onClose}>
      <div className="modal" onClick={(e) => e.stopPropagation()}>
        <h2>New Project</h2>
        <p className="subtle" style={{ marginBottom: 14 }}>
          Starts empty. No sample data, no placeholder contracts. Upload something real.
        </p>
        <div className="field">
          <label>Project Name</label>
          <input autoFocus value={name} onChange={(e) => setName(e.target.value)} placeholder="e.g. Riverside HQ - Boardroom AV" />
        </div>
        <div className="field">
          <label>Description (optional)</label>
          <textarea rows={3} value={description} onChange={(e) => setDescription(e.target.value)} />
        </div>
        <div className="modal-actions">
          <button className="ghost" onClick={onClose}>Cancel</button>
          <button className="primary" disabled={!name.trim() || busy} onClick={submit}>
            {busy ? 'Creating…' : 'Create Project'}
          </button>
        </div>
      </div>
    </div>
  )
}
