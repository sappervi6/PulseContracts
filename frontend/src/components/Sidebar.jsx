import React from 'react'

const NAV = [
  { key: 'dashboard', label: 'Dashboard' },
  { key: 'documents', label: 'Documents' },
  { key: 'workspace', label: 'Contract Analysis' },
  { key: 'register', label: 'Requirement Register' },
  { key: 'conflicts', label: 'Conflicts' },
  { key: 'assistant', label: 'AI Assistant' },
]

export default function Sidebar({ projects, activeProjectId, onSelectProject, onNewProject, view, onSetView }) {
  return (
    <div className="sidebar">
      <div className="brand">
        CONTRACT IQ
        <small>PulseIQ // AV Delivery Intelligence</small>
      </div>

      <div className="project-picker">
        <label style={{ display: 'block', fontSize: 10, color: 'var(--text-dim)', marginBottom: 4, textTransform: 'uppercase' }}>
          Project
        </label>
        <select
          value={activeProjectId || ''}
          onChange={(e) => onSelectProject(e.target.value)}
        >
          <option value="" disabled>Select a project…</option>
          {projects.map((p) => (
            <option key={p.id} value={p.id}>{p.name}</option>
          ))}
        </select>
        <button className="ghost" style={{ width: '100%', marginTop: 8 }} onClick={onNewProject}>
          + New Project
        </button>
      </div>

      <div className="nav-section-label">Workspace</div>
      {NAV.map((item) => (
        <div
          key={item.key}
          className={`nav-item ${view === item.key ? 'active' : ''}`}
          onClick={() => onSetView(item.key)}
        >
          {item.label}
        </div>
      ))}
    </div>
  )
}
