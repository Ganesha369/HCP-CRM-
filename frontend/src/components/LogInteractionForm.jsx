import { useSelector, useDispatch } from 'react-redux'
import { fieldChanged, formReset, saveInteraction } from '../store/interactionSlice'

const SENTIMENTS = [
  { key: 'positive', label: 'Positive' },
  { key: 'neutral', label: 'Neutral' },
  { key: 'negative', label: 'Negative' },
]

const TYPES = [
  { key: 'meeting', label: 'Meeting' },
  { key: 'call', label: 'Call' },
  { key: 'email', label: 'Email' },
  { key: 'conference', label: 'Conference' },
]

export default function LogInteractionForm() {
  const dispatch = useDispatch()
  const { form, status } = useSelector((s) => s.interaction)

  const set = (field) => (e) => dispatch(fieldChanged({ field, value: e.target.value }))

  return (
    <section className="panel">
      <div className="panel-header">
        <div>
          <div className="panel-title">Log HCP Interaction</div>
          <div className="panel-subtitle">Structured form — every field below is also filled automatically by the AI assistant on the right</div>
        </div>
      </div>

      <div className="form-body">
        <div className="field-group">
          <label className="field-label">HCP Name</label>
          <input
            className="control"
            placeholder="Search or select HCP..."
            value={form.hcp_name_raw}
            onChange={set('hcp_name_raw')}
          />
        </div>

        <div className="field-row field-group">
          <div>
            <label className="field-label">Interaction Type</label>
            <select className="control" value={form.interaction_type} onChange={set('interaction_type')}>
              {TYPES.map((t) => (
                <option key={t.key} value={t.key}>{t.label}</option>
              ))}
            </select>
          </div>
          <div>
            <label className="field-label">Date</label>
            <input type="date" className="control" value={form.date} onChange={set('date')} />
          </div>
        </div>

        <div className="field-group">
          <label className="field-label">Attendees</label>
          <input className="control" placeholder="Enter attendees..." value={form.attendees} onChange={set('attendees')} />
        </div>

        <div className="field-group">
          <label className="field-label">Topics Discussed</label>
          <textarea className="control" placeholder="Enter key discussion points..." value={form.topics_discussed} onChange={set('topics_discussed')} />
        </div>

        <hr className="section-divider" />

        <div className="field-group">
          <label className="field-label">Materials Shared</label>
          <input className="control" placeholder="No materials selected" value={form.materials_shared} onChange={set('materials_shared')} />
        </div>

        <div className="field-group">
          <label className="field-label">Samples Distributed</label>
          <input className="control" placeholder="No samples added" value={form.samples_distributed} onChange={set('samples_distributed')} />
        </div>

        <div className="field-group">
          <label className="field-label">Observed / Inferred HCP Sentiment</label>
          <div className="sentiment-row">
            {SENTIMENTS.map((s) => (
              <div
                key={s.key}
                className={`sentiment-pill ${s.key} ${form.sentiment === s.key ? 'active' : ''}`}
                onClick={() => dispatch(fieldChanged({ field: 'sentiment', value: s.key }))}
              >
                {s.label}
              </div>
            ))}
          </div>
        </div>

        <div className="field-group">
          <label className="field-label">Outcomes</label>
          <textarea className="control" placeholder="Key takeaways or agreements..." value={form.outcomes} onChange={set('outcomes')} />
        </div>

        <div className="field-group">
          <label className="field-label">Follow-up Actions</label>
          <textarea className="control" placeholder="Enter next steps or tasks..." value={form.follow_up_actions} onChange={set('follow_up_actions')} />
        </div>

        {form.suggested_next_steps && (
          <div className="field-group">
            <div className="ai-suggestion-box">
              <div className="label">✨ AI suggested next steps</div>
              {form.suggested_next_steps}
            </div>
          </div>
        )}
      </div>

      <div className="form-footer">
        <button className="btn btn-ghost" onClick={() => dispatch(formReset())}>Clear</button>
        <div style={{ display: 'flex', alignItems: 'center', gap: 14 }}>
          {status === 'saved' && <span className="save-status saved">Saved</span>}
          {status === 'saving' && <span className="save-status">Saving…</span>}
          <button
            className="btn btn-primary"
            disabled={!form.hcp_name_raw || status === 'saving'}
            onClick={() => dispatch(saveInteraction(form))}
          >
            Save Interaction
          </button>
        </div>
      </div>
    </section>
  )
}
