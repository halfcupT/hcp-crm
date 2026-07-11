# AI-First CRM — HCP Module: Log Interaction Screen

A prototype of the **Log HCP Interaction** screen for an AI-first pharma CRM, built for
field representatives. The screen offers two equivalent ways to log an interaction with
a Healthcare Professional (HCP):

1. A **structured form** (left panel) — traditional fields a rep fills in manually.
2. A **conversational AI Assistant** (right panel) — the rep describes the visit in
   plain English and a **LangGraph agent** (running on **Groq**) extracts the structured
   data and saves it, using the same database as the form.

Both paths write to the same `interactions` table, so a rep who prefers typing a quick
note gets exactly the same CRM record as one who fills out the form.

---

## Tech stack

| Layer | Choice |
|---|---|
| Frontend | React 18 + Redux Toolkit (Vite) |
| Backend | Python, FastAPI |
| AI agent framework | **LangGraph** (explicit `StateGraph`, not just the prebuilt helper) |
| LLMs | Groq — `gemma2-9b-it` (router/chat) + `llama-3.3-70b-versatile` (tool-internal reasoning) |
| Database | PostgreSQL (SQLAlchemy ORM) |
| Font | Google Inter |

---

## Role of the LangGraph agent

The LangGraph agent is the reasoning layer behind the "AI Assistant" chat panel. It sits
between the rep's free-text message and the CRM database, and its job is to **decide what
the rep wants and carry it out using tools**, rather than just chatting.

Concretely, on every message the graph:
1. **Routes** — a lightweight Groq model (`gemma2-9b-it`) reads the message plus the system
   prompt describing the CRM context, and decides whether a tool call is needed and which
   one (log a new interaction? edit an old one? summarize a note? suggest follow-ups?
   search for an HCP/material?).
2. **Acts** — if a tool is selected, LangGraph's `ToolNode` executes it. Tools that need
   heavier reasoning (entity extraction, summarization, follow-up generation) call a second,
   larger Groq model (`llama-3.3-70b-versatile`) internally.
3. **Loops** — control returns to the router node, which sees the tool's result and either
   calls another tool or produces a final natural-language reply to the rep (e.g. "Logged
   your visit with Dr. Sharma — sentiment: positive.").
4. **Responds** — FastAPI returns the reply plus which tools fired plus the resulting
   interaction record, so the React form on the left can update itself live.

This mirrors how a human CRM admin would work: listen to what the rep says, figure out
the right action, do it, confirm it back in plain language.

Graph shape (see `backend/app/agent/graph.py`):

```
   ┌────────┐   tool_calls present    ┌───────┐
   │ agent  │ ───────────────────────▶│ tools │
   │(router)│◀─────────────────────── │ (Node)│
   └───┬────┘      tool result        └───────┘
       │ no tool_calls
       ▼
      END (final reply to rep)
```

---

## The 5 LangGraph tools

| # | Tool | Purpose |
|---|---|---|
| 1 | **`log_interaction`** *(mandatory)* | Takes the rep's raw chat text, calls the LLM to extract structured fields (HCP name, interaction type, attendees, topics, materials/samples, sentiment, outcomes, follow-ups), and saves a new `Interaction` row. |
| 2 | **`edit_interaction`** *(mandatory)* | Patches an existing interaction by ID (or `"latest"`) with a JSON object of field changes — e.g. correcting sentiment or adding a missed detail after the fact. |
| 3 | **`summarize_notes`** | Condenses a long free-text note (e.g. a transcribed voice memo) into 2–4 clean bullet points for the "Topics Discussed" field, without creating a full record. |
| 4 | **`suggest_followups`** | Given a logged interaction, asks the LLM for 2–4 concrete next steps (schedule follow-up, send a specific document, add to an advisory board list) and stores them on the record — this powers the "AI Suggested Follow-ups" section. |
| 5 | **`search_hcp_materials`** | Looks up an HCP by name or a marketing material/drug sample by name, backing the "Search or select HCP" and "Materials Shared / Samples Distributed" fields. |

Tool implementations live in `backend/app/agent/tools.py`. Each tool opens its own DB
session, so tools are independently testable and safe to call in any order the agent
chooses.

---

## Project structure

```
hcp-crm/
├── backend/
│   ├── app/
│   │   ├── agent/
│   │   │   ├── graph.py      # LangGraph StateGraph (router + tools + loop)
│   │   │   ├── llm.py        # Groq client setup (gemma2-9b-it / llama-3.3-70b-versatile)
│   │   │   └── tools.py      # the 5 tools
│   │   ├── routers/
│   │   │   ├── chat.py       # POST /api/chat — talks to the agent
│   │   │   └── interactions.py  # CRUD for the structured form
│   │   ├── database.py       # SQLAlchemy engine/session
│   │   ├── models.py         # HCP, Material, Interaction ORM models
│   │   ├── schemas.py        # Pydantic request/response models
│   │   ├── crud.py           # DB helper functions shared by routers + tools
│   │   └── main.py           # FastAPI app, CORS, startup
│   ├── seed_data.py          # optional: seeds demo HCPs/materials
│   ├── requirements.txt
│   └── .env.example
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   │   ├── LogInteractionForm.jsx  # structured form (left panel)
│   │   │   └── ChatAssistant.jsx       # AI chat panel (right panel)
│   │   ├── store/            # Redux Toolkit slices
│   │   ├── api/api.js        # fetch wrapper for the backend
│   │   ├── App.jsx
│   │   └── index.css         # Inter font + design tokens
│   └── package.json
└── docker-compose.yml         # local Postgres for quick setup
```

---

## Setup & running locally

### 1. Database (Postgres)
```bash
docker compose up -d          # starts Postgres on localhost:5432
```
(Or point `DATABASE_URL` at any existing Postgres/MySQL-compatible instance.)

### 2. Backend
```bash
cd backend
python -m venv venv && source venv/bin/activate   # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
# edit .env and paste your Groq API key from https://console.groq.com/keys
python seed_data.py            # optional demo data
uvicorn app.main:app --reload --port 8000
```
Backend runs at `http://localhost:8000`. Health check: `GET /api/health`.

### 3. Frontend
```bash
cd frontend
npm install
npm run dev
```
Frontend runs at `http://localhost:5173`.

### 4. Try it
- Fill the structured form on the left and click **Save Interaction**.
- Or type into the **AI Assistant** on the right, e.g.:
  - `Met Dr. Priya Sharma today, discussed OncoBoost Phase III data, she seemed very positive, left the data sheet and a sample pack`
  - `Edit the latest interaction, change sentiment to Neutral`
  - `What should I do next for that interaction?` (triggers `suggest_followups`)
  - `Find Dr. Mehta` (triggers `search_hcp_materials`)

---

## API reference (backend)

| Method | Path | Purpose |
|---|---|---|
| GET | `/api/health` | Health check |
| GET | `/api/interactions` | List interactions |
| POST | `/api/interactions` | Create interaction (structured form) |
| GET | `/api/interactions/{id}` | Get one interaction |
| PATCH | `/api/interactions/{id}` | Update an interaction |
| DELETE | `/api/interactions/{id}` | Delete an interaction |
| GET | `/api/interactions/search/hcps?q=` | Search HCPs |
| GET | `/api/interactions/search/materials?q=` | Search materials/samples |
| POST | `/api/chat` | Send a message to the LangGraph agent |

---

## Notes / assumptions

- This is an assignment prototype: tables are auto-created on startup
  (`Base.metadata.create_all`) rather than using Alembic migrations.
- The agent is stateless per request (no conversation memory across turns) to keep the
  scope focused on the 5 required tools; adding a `checkpointer` to `graph.py` would give
  it multi-turn memory if needed.
- Voice-note transcription itself (the mic button) is stubbed in the UI — the
  `summarize_notes` tool is ready to receive a transcript once a speech-to-text step is
  wired in.
