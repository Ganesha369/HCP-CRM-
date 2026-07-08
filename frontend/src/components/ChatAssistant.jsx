import { useState, useRef, useEffect } from 'react'
import { useSelector, useDispatch } from 'react-redux'
import { sendMessage, userMessageAdded } from '../store/chatSlice'
import { interactionHydrated } from '../store/interactionSlice'

export default function ChatAssistant() {
  const dispatch = useDispatch()
  const { messages, status } = useSelector((s) => s.chat)
  const activeInteractionId = useSelector((s) => s.interaction.form.id)
  const [draft, setDraft] = useState('')
  const scrollRef = useRef(null)

  useEffect(() => {
    scrollRef.current?.scrollTo({ top: scrollRef.current.scrollHeight, behavior: 'smooth' })
  }, [messages, status])

  const handleSend = async () => {
    const text = draft.trim()
    if (!text || status === 'thinking') return
    dispatch(userMessageAdded(text))
    setDraft('')
    const action = await dispatch(sendMessage({ message: text, activeInteractionId }))
    if (sendMessage.fulfilled.match(action) && action.payload.interaction) {
      dispatch(interactionHydrated(action.payload.interaction))
    }
  }

  const handleKeyDown = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault()
      handleSend()
    }
  }

  return (
    <section className="panel chat-panel">
      <div className="panel-header">
        <div>
          <div className="panel-title">AI Assistant</div>
          <div className="panel-subtitle">Log the interaction via chat — powered by LangGraph + Groq</div>
        </div>
      </div>

      <div className="chat-messages" ref={scrollRef}>
        {messages.map((m, i) => (
          <div key={i} className={`msg ${m.role}`}>
            {m.content}
            {m.tool_used && <div className="tool-tag">{m.tool_used}</div>}
          </div>
        ))}
        {status === 'thinking' && (
          <div className="typing-indicator"><span /><span /><span /></div>
        )}
      </div>

      <div className="chat-input-row">
        <textarea
          className="chat-input"
          rows={1}
          placeholder="Describe interaction..."
          value={draft}
          onChange={(e) => setDraft(e.target.value)}
          onKeyDown={handleKeyDown}
        />
        <button className="btn-send" onClick={handleSend} disabled={status === 'thinking' || !draft.trim()}>
          Send
        </button>
      </div>
    </section>
  )
}
