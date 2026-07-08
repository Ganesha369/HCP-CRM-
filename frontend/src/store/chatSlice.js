import { createSlice, createAsyncThunk } from '@reduxjs/toolkit'
import api from '../api/client'

const sessionId = crypto.randomUUID()

export const sendMessage = createAsyncThunk(
  'chat/send',
  async ({ message, activeInteractionId }) => {
    const { data } = await api.post('/api/chat', {
      session_id: sessionId,
      message,
      active_interaction_id: activeInteractionId || null,
    })
    return data
  }
)

const chatSlice = createSlice({
  name: 'chat',
  initialState: {
    sessionId,
    messages: [
      {
        role: 'assistant',
        content:
          "Hi! Tell me about a visit — e.g. \"Met Dr. Sarah Chen, discussed Product X efficacy data, she was positive and wants the new brochure.\" I'll log it for you.",
        tool_used: null,
      },
    ],
    status: 'idle', // idle | thinking | error
  },
  reducers: {
    userMessageAdded(state, action) {
      state.messages.push({ role: 'user', content: action.payload, tool_used: null })
    },
  },
  extraReducers: (builder) => {
    builder
      .addCase(sendMessage.pending, (state) => {
        state.status = 'thinking'
      })
      .addCase(sendMessage.fulfilled, (state, action) => {
        state.status = 'idle'
        state.messages.push({
          role: 'assistant',
          content: action.payload.reply,
          tool_used: action.payload.tool_used,
        })
      })
      .addCase(sendMessage.rejected, (state, action) => {
        state.status = 'error'
        state.messages.push({
          role: 'assistant',
          content: `Something went wrong: ${action.error.message}`,
          tool_used: null,
        })
      })
  },
})

export const { userMessageAdded } = chatSlice.actions
export default chatSlice.reducer
