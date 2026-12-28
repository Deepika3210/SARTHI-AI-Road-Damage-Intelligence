import React, { useEffect, useRef, useState } from 'react'
import { BookOpen, Bot, Send, User } from 'lucide-react'
import Layout from '../components/Layout'
import { chatbotAPI } from '../services/api'

const SUGGESTIONS = [
  'What is the difference between D20 alligator crack and D40 pothole?',
  'How do I submit a road damage report with GPS location?',
  'What do report statuses Pending, Under Review, and Resolved mean?',
  'What repair methods are recommended for longitudinal cracks (D00)?',
]

export default function ChatbotPage() {
  const [sessionId, setSessionId] = useState(() => localStorage.getItem('sarthi_chat_session') || '')
  const [messages, setMessages] = useState([
    {
      role: 'assistant',
      message:
        'Hello! I am SARTHI AI ASSISTANT. Ask me about road damage categories (D00, D10, D20, D40), reporting steps, status meanings, or municipal maintenance practices.',
      sources: [],
      provider: 'local_rag_knowledge_base',
    },
  ])
  const [input, setInput] = useState('')
  const [sending, setSending] = useState(false)
  const [kbInfo, setKbInfo] = useState(null)
  const bottomRef = useRef(null)

  useEffect(() => {
    chatbotAPI.knowledge().then((r) => setKbInfo(r.data)).catch(() => {})
    if (sessionId) {
      chatbotAPI
        .history(sessionId)
        .then((r) => {
          if (r.data?.messages?.length) setMessages(r.data.messages)
        })
        .catch(() => {})
    }
  }, [])

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages])

  const sendMessage = async (text) => {
    const query = (text ?? input).trim()
    if (!query || sending) return

    setMessages((prev) => [...prev, { role: 'user', message: query }])
    if (!text) setInput('')
    setSending(true)

    try {
      const res = await chatbotAPI.ask({ message: query, session_id: sessionId || undefined })
      if (res.data.session_id && res.data.session_id !== sessionId) {
        setSessionId(res.data.session_id)
        localStorage.setItem('sarthi_chat_session', res.data.session_id)
      }
      setMessages((prev) => [
        ...prev,
        {
          role: 'assistant',
          message: res.data.answer,
          sources: res.data.sources || [],
          provider: res.data.provider,
        },
      ])
    } catch {
      setMessages((prev) => [
        ...prev,
        { role: 'assistant', message: 'Sorry, I could not process your question right now. Please try again.' },
      ])
    } finally {
      setSending(false)
    }
  }

  return (
    <Layout title="SARTHI AI Assistant (RAG)">
      <div className="grid-3" style={{ alignItems: 'start' }}>
        {/* Chat Column (spans 2 cols via inline gridColumn) */}
        <div className="card" style={{ gridColumn: 'span 2', display: 'flex', flexDirection: 'column', height: '74vh' }}>
          <div className="card-header">
            <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
              <Bot size={20} color="var(--teal)" />
              <h2 className="card-title">SARTHI AI ASSISTANT</h2>
            </div>
            <span className="badge badge-teal">RAG Enabled</span>
          </div>

          <div style={{ flex: 1, overflowY: 'auto', display: 'flex', flexDirection: 'column', gap: 14, paddingRight: 6 }}>
            {messages.map((m, idx) => (
              <div
                key={idx}
                style={{
                  alignSelf: m.role === 'user' ? 'flex-end' : 'flex-start',
                  maxWidth: '85%',
                  background: m.role === 'user' ? 'rgba(20,184,166,0.16)' : 'var(--bg-input)',
                  border: `1px solid ${m.role === 'user' ? 'rgba(20,184,166,0.35)' : 'var(--border-subtle)'}`,
                  padding: '12px 14px',
                  borderRadius: 12,
                }}
              >
                <div style={{ display: 'flex', alignItems: 'center', gap: 6, fontSize: '0.75rem', color: 'var(--text-secondary)', marginBottom: 4 }}>
                  {m.role === 'user' ? <User size={13} /> : <Bot size={13} color="var(--teal)" />}
                  <b>{m.role === 'user' ? 'You' : 'SARTHI AI'}</b>
                  {m.provider && <span>• {m.provider}</span>}
                </div>
                <div style={{ whiteSpace: 'pre-wrap', fontSize: '0.92rem' }}>{m.message}</div>

                {m.sources?.length > 0 && (
                  <div style={{ marginTop: 10, paddingTop: 8, borderTop: '1px solid var(--border-subtle)', fontSize: '0.76rem', color: 'var(--text-secondary)' }}>
                    <b>Retrieved Sources:</b>{' '}
                    {m.sources.map((s, sIdx) => `${s.document} (${s.title}, score ${s.score})`).join(' | ')}
                  </div>
                )}
              </div>
            ))}
            {sending && (
              <div style={{ color: 'var(--text-secondary)', fontSize: '0.86rem' }}>SARTHI AI is retrieving context...</div>
            )}
            <div ref={bottomRef} />
          </div>

          <form
            onSubmit={(e) => {
              e.preventDefault()
              sendMessage()
            }}
            style={{ display: 'flex', gap: 10, marginTop: 14, paddingTop: 12, borderTop: '1px solid var(--border-subtle)' }}
          >
            <input
              className="form-control"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              placeholder="Ask about potholes, cracks, reporting, or maintenance..."
            />
            <button type="submit" className="btn btn-primary" disabled={sending || !input.trim()}>
              <Send size={16} /> Send
            </button>
          </form>
        </div>

        {/* Sidebar Knowledge Panel */}
        <div className="card">
          <h3 className="card-title" style={{ display: 'flex', alignItems: 'center', gap: 8, marginBottom: 12 }}>
            <BookOpen size={17} color="var(--blue)" /> Knowledge Base & Prompts
          </h3>

          <div style={{ display: 'grid', gap: 8, marginBottom: 18 }}>
            {SUGGESTIONS.map((q) => (
              <button
                key={q}
                type="button"
                className="btn btn-outline btn-sm"
                style={{ justifyContent: 'flex-start', textAlign: 'left', whiteSpace: 'normal', height: 'auto', padding: '8px 10px' }}
                onClick={() => sendMessage(q)}
              >
                {q}
              </button>
            ))}
          </div>

          {kbInfo && (
            <div style={{ borderTop: '1px solid var(--border-subtle)', paddingTop: 12 }}>
              <div style={{ fontSize: '0.82rem', fontWeight: 600, marginBottom: 8 }}>
                Indexed RAG Documents ({kbInfo.total_chunks} chunks)
              </div>
              <div style={{ display: 'grid', gap: 6, fontSize: '0.8rem', color: 'var(--text-secondary)' }}>
                {kbInfo.documents?.map((d) => (
                  <div key={d.document} style={{ display: 'flex', justifyContent: 'space-between' }}>
                    <span>{d.document}</span>
                    <span>{d.chunks} chunks</span>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      </div>
    </Layout>
  )
}

