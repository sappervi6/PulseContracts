import React, { useEffect, useState, useCallback } from 'react'
import { api } from './api'
import Sidebar from './components/Sidebar'
import NewProjectModal from './components/NewProjectModal'
import Documents from './components/Documents'
import Workspace from './components/Workspace'
import Register from './components/Register'
import Conflicts from './components/Conflicts'
import Assistant from './components/Assistant'
import Dashboard from './components/Dashboard'

export default function App() {
  const [projects, setProjects] = useState([])
  const [projectId, setProjectId] = useState(null)
  const [view, setView] = useState('dashboard')
  const [showNewProject, setShowNewProject] = useState(false)
  const [workspaceDocId, setWorkspaceDocId] = useState(null)

  const loadProjects = useCallback(async () => {
    const data = await api.listProjects()
    setProjects(data)
    if (!projectId && data.length) setProjectId(data[0].id)
    if (data.length === 0) setShowNewProject(true)
  }, [projectId])

  useEffect(() => { loadProjects() }, [])

  const createProject = async (name, description) => {
    const p = await api.createProject(name, description)
    await loadProjects()
    setProjectId(p.id)
  }

  const openInWorkspace = (docId) => {
    setWorkspaceDocId(docId)
    setView('workspace')
  }

  return (
    <div className="app-shell">
      <Sidebar
        projects={projects}
        activeProjectId={projectId}
        onSelectProject={setProjectId}
        onNewProject={() => setShowNewProject(true)}
        view={view}
        onSetView={setView}
      />
      <div className="main-panel">
        {view === 'dashboard' && <Dashboard projectId={projectId} />}
        {view === 'documents' && <Documents projectId={projectId} onOpenInWorkspace={openInWorkspace} />}
        {view === 'workspace' && <Workspace projectId={projectId} initialDocId={workspaceDocId} />}
        {view === 'register' && <Register projectId={projectId} />}
        {view === 'conflicts' && <Conflicts projectId={projectId} />}
        {view === 'assistant' && <Assistant projectId={projectId} />}
      </div>

      {showNewProject && (
        <NewProjectModal
          onClose={() => setShowNewProject(false)}
          onCreate={createProject}
        />
      )}
    </div>
  )
}
