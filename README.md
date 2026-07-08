
# HCP CRM — Log Interaction Screen (AI-first)

An AI-first "Log HCP Interaction" screen for a pharma CRM. A field rep can log
a visit to a Healthcare Professional (HCP) two ways:

1. **Structured form** — fill in every field by hand.
2. **Conversational AI assistant** — type (or paste a voice transcript) like
   *"Met Dr. Sarah Chen, discussed Product X efficacy data, she was positive
   and wants the new brochure"* and a **LangGraph agent** extracts the
   structured fields with an LLM and fills the form live.

Both paths write to the same database record, so the form and the chat stay
in sync.

---

## Stack

| Layer      | Tech |
|------------|------|
| Frontend   | React + Redux Toolkit |
| Backend    | Python + FastAPI |
| AI agent   | LangGraph |
| LLM        | Groq — `gemma2-9b-it` (extraction) + `llama-3.3-70b-versatile` (agent reasoning / follow-up suggestions) |
| Database   | SQLite by default (zero setup), swappable to Postgres/MySQL via one env var |
| Font       | Google Inter |

---

## Project structure

```
hcp-crm/
├── backend/
│   ├── app/
│   │   ├── agent/
│   │   │   ├── llm.py        # Groq client wrapper
│   │   │   ├── tools.py      # the 6 LangGraph tools
│   │   │   └── graph.py      # the LangGraph agent graph (ReAct loop)
│   │   ├── routers/
│   │   │   ├── interactions.py  # structured-form CRUD REST endpoints
│   │   │   └── chat.py          # /api/chat — talks to the agent
│   │   ├── config.py
│   │   ├── database.py
│   │   ├── models.py          # SQLAlchemy tables
│   │   ├── schemas.py         # Pydantic request/response models
│   │   └── main.py            # FastAPI app entrypoint
│   ├── requirements.txt
│   └── .env.example
└── frontend/
    ├── src/
    │   ├── components/
    │   │   ├── LogInteractionForm.jsx
    │   │   └── ChatAssistant.jsx
    │   ├── store/              # Redux slices
    │   ├── api/client.js
    │   ├── App.jsx
    │   └── index.css
    ├── package.json
    └── .env.example
```

---

## Setup — from zero

### 1. Get a free Groq API key
Go to **https://console.groq.com/keys**, sign up, click "Create API Key", copy it.

### 2. Backend

```bash
cd backend
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt

cp .env.example .env
# open .env and paste your key into GROQ_API_KEY=

uvicorn app.main:app --reload --port 8000
```

The API is now at `http://localhost:8000` (docs at `/docs`). A `hcp_crm.db`
SQLite file is created automatically on first run — no database setup
needed. To use Postgres instead, set `DATABASE_URL` in `.env` and re-run.

### 3. Frontend

```bash
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173`. The Vite dev server proxies `/api` calls to
the backend automatically (see `vite.config.js`).

That's it — both the form and the chat assistant are live.

---

## LangGraph agent — role & tools

**Role of the agent:** it sits behind the chat panel and acts as the rep's
data-entry assistant. Given a free-text message, it decides whether the rep
is describing a *new* interaction or editing an *existing* one, calls the
right tool(s) (possibly several in sequence — e.g. log the interaction, then
generate follow-up suggestions for it), and replies in plain language while
pushing the structured result back to the frontend so the form updates
itself live. It's implemented as a classic LangGraph ReAct loop:
`agent node → (tool calls?) → tools node → agent node → ... → end`.

### The 6 tools

| Tool | Purpose |
|------|---------|
| **`log_interaction`** *(required)* | Creates a new interaction. Sends the rep's raw text to Groq (`gemma2-9b-it`) with an extraction prompt that returns structured JSON (HCP name, type, attendees, topics, materials, samples, sentiment, outcomes, follow-ups), then saves it to the DB. |
| **`edit_interaction`** *(required)* | Updates an already-logged interaction by id — e.g. "change the sentiment to positive" or "add that I gave a sample". |
| `get_hcp_details` | Looks up an HCP by name (or registers a new one) to enrich the record with specialty/hospital. |
| `search_materials` | Searches (or creates) catalog entries for brochures/samples to attach. |
| `analyze_sentiment` | Classifies the tone of a note when the rep doesn't state sentiment explicitly. |
| `suggest_followup` | Uses the larger model (`llama-3.3-70b-versatile`) to propose 2-3 next-best-actions for the rep, saved onto the interaction and shown in the "AI suggested next steps" box. |

All tools live in `backend/app/agent/tools.py`, bound to a live DB session
per-request in `backend/app/agent/graph.py`.

---

## What each screen does

- **Structured form (left):** manual entry, saved via plain REST (`POST/PUT /api/interactions`) — no LLM involved.
- **AI assistant (right):** conversational entry. Every assistant reply that
  triggered a tool shows a small tag (e.g. `log_interaction`) so it's
  obvious which tool ran. The form on the left hydrates live from the
  agent's output.

---

## Notes / assumptions

- SQLite is used by default so the project runs with zero external setup;
  swapping to Postgres is a one-line env var change, and the ORM (SQLAlchemy)
  doesn't need any code changes either way.
- The chat keeps a simple per-session history in the `chat_messages` table
  as an audit trail of what was said.
- CORS is open to `localhost:5173`/`3000` for local dev only — restrict
  `CORS_ORIGINS` before deploying anywhere real.

# HCP-CRM-

