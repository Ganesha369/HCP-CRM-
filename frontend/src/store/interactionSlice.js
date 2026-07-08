import { createSlice, createAsyncThunk } from '@reduxjs/toolkit'
import api from '../api/client'

const emptyForm = {
  id: null,
  hcp_name_raw: '',
  interaction_type: 'meeting',
  date: new Date().toISOString().slice(0, 10),
  time: new Date().toTimeString().slice(0, 5),
  attendees: '',
  topics_discussed: '',
  materials_shared: '',
  samples_distributed: '',
  sentiment: 'neutral',
  outcomes: '',
  follow_up_actions: '',
  suggested_next_steps: '',
}

export const saveInteraction = createAsyncThunk(
  'interaction/save',
  async (form) => {
    const payload = { ...form }
    delete payload.time
    delete payload.suggested_next_steps
    if (form.id) {
      const { data } = await api.put(`/api/interactions/${form.id}`, payload)
      return data
    }
    const { data } = await api.post('/api/interactions', payload)
    return data
  }
)

const interactionSlice = createSlice({
  name: 'interaction',
  initialState: {
    form: emptyForm,
    status: 'idle', // idle | saving | saved | error
    error: null,
  },
  reducers: {
    fieldChanged(state, action) {
      const { field, value } = action.payload
      state.form[field] = value
    },
    formReset(state) {
      state.form = { ...emptyForm, date: new Date().toISOString().slice(0, 10) }
      state.status = 'idle'
    },
    // Called when the AI agent logs/edits an interaction via chat —
    // syncs the structured form live with what the agent captured.
    interactionHydrated(state, action) {
      const i = action.payload
      state.form = {
        ...state.form,
        id: i.id,
        hcp_name_raw: i.hcp_name_raw ?? state.form.hcp_name_raw,
        interaction_type: i.interaction_type ?? state.form.interaction_type,
        attendees: i.attendees ?? state.form.attendees,
        topics_discussed: i.topics_discussed ?? state.form.topics_discussed,
        materials_shared: i.materials_shared ?? state.form.materials_shared,
        samples_distributed: i.samples_distributed ?? state.form.samples_distributed,
        sentiment: i.sentiment ?? state.form.sentiment,
        outcomes: i.outcomes ?? state.form.outcomes,
        follow_up_actions: i.follow_up_actions ?? state.form.follow_up_actions,
        suggested_next_steps: i.suggested_next_steps ?? state.form.suggested_next_steps,
      }
    },
  },
  extraReducers: (builder) => {
    builder
      .addCase(saveInteraction.pending, (state) => {
        state.status = 'saving'
      })
      .addCase(saveInteraction.fulfilled, (state, action) => {
        state.status = 'saved'
        state.form.id = action.payload.id
      })
      .addCase(saveInteraction.rejected, (state, action) => {
        state.status = 'error'
        state.error = action.error.message
      })
  },
})

export const { fieldChanged, formReset, interactionHydrated } = interactionSlice.actions
export default interactionSlice.reducer
