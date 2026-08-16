import React, { useEffect, useState, useCallback, useRef } from 'react'
import { api } from '../api'

const SUGGESTED = [
  'What are our major contractual obligations?',
  'What does the contractor have to provide?',
  'What requires Owner approval?',
  'What can prevent us from starting work?',
  'What submittals are required?',
  'What are the notification requirements?',
  'What responsibilities are assigned to other trades?',
  'What could create scope exposure?',
  'What must be completed before final verification?',
  'What are the warranty response requirements?',
]

export default function Assistant({ projectId }) {
  const [messages, setMessages] = useState([])
  const [question, setQuestion] = useState('')
  const [busy, setBusy] = useState(false)
  const logRef = useRef(null)

  const load = useCallback(async () => {
    if (!projectId) return
    setMessages(await api.getChatHistory(projectId))
  }, [projectId])

  useEffect(() => { load() }, [load])
  useEffect(() => { logRef.current?.scrollTo(0, logRef.current.scrollHeight) }, [messages])

  const send = async (q) => {
    const text = (q || question).trim()
    if (!text || busy) return
    setBusy(true)
    setQuestion('')
    setMessages((m) => [...m, { id: 'tmp', role: 'user', content: text, citations_json: '[]', created_at: new Date().toISOString() }])
    try {
      await api.askAssistant(projectId, text)
      await load()
    } finally {
      setBusy(false)
    }
  }

  if (!projectId) return <div className="empty-state">Select or create a project first.</div>

  return (
    <div>
      <div className="page-header">
        <div>
          <h1>AI Assistant</h1>
          <div className="subtle">Answers only from your uploaded documents. If it's not in there, it'll tell you that instead of making something up.</div>
        </div>
      </div>

      <div className="chat-pane">
        <div className="chat-log" ref={logRef}>
          {messages.length === 0 && (
            <div style={{ marginBottom: 16 }}>
              <div className="subtle" style={{ marginBottom: 8 }}>Try one of these:</div>
              <div style={{ display: 'flex', flexWrap: 'wrap', gap: 6 }}>
                {SUGGESTED.map((s) => (
                  <button key={s} className="ghost" style={{ fontSize: 11.5 }} onClick={() => send(s)}>{s}</button>
                ))}
              </div>
            </div>
          )}
          {messages.map((m) => {
            let citations = []
            try { citations = JSON.parse(m.citations_json || '[]') } catch (_) {}
            return (
              <div key={m.id} className={`chat-msg ${m.role}`}>
                <div className="bubble">{m.content}</div>
                {citations.length > 0 && (
                  <div className="citations">
                    Sources: {citations.map((c, i) => `${c.document} (p.${c.page})`).join(' · ')}
                  </div>
                )}
              </div>
            )
          })}
          {busy && <div className="chat-msg assistant"><div className="bubble subtle">Thinking (checking the actual documents, not guessing)…</div></div>}
        </div>
        <div className="chat-input-row">
          <textarea
            value={question}
            onChange={(e) => setQuestion(e.target.value)}
            placeholder="Ask about obligations, submittals, dependencies, deadlines…"
            onKeyDown={(e) => { if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); send() } }}
          />
          <button className="primary" disabled={busy || !question.trim()} onClick={() => send()}>Ask</button>
        </div>
      </div>
    </div>
  )
}
