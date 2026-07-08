import LogInteractionForm from './components/LogInteractionForm'
import ChatAssistant from './components/ChatAssistant'

export default function App() {
  return (
    <div className="app-shell">
      <header className="app-header">
        <div className="brand">
          <div className="brand-mark">Rx</div>
          <div className="brand-text">
            <div className="title">HCP CRM</div>
            <div className="subtitle">Field Interaction Log</div>
          </div>
        </div>
        <div className="header-pill">Agent online</div>
      </header>

      <main className="workspace">
        <LogInteractionForm />
        <ChatAssistant />
      </main>
    </div>
  )
}
