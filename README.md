# Mentora — Agentic AI Learning Coach

**Team:** LUMORA
**Category:** Open Category
**Status:** Prototype submission

---

## 1. Purpose

Most learning platforms tell a student *whether* an answer is right or wrong, but not
*why* they got it wrong. Students end up repeating the same mistakes without ever
addressing the underlying misconception, which drives heavy reliance on expensive
private tuition — a real barrier for O/Level and A/Level students outside Sri Lanka's
major urban areas.

**Mentora** is an agentic AI learning coach that reacts to *misconceptions*, not just
correctness. Instead of asking "did the student get this right?", it asks "why does the
student keep making this specific mistake?" — and autonomously decides how to intervene,
remembers the pattern across sessions, and adapts future difficulty accordingly.

This prototype covers O/Level Mathematics across four topics: Algebraic Equations,
Algebraic Fractions, Geometry & Theorems, and Indices & Logarithms.

## 2. Tech Stack



| Layer         | Technology                                             |
|---------------|---------------------------------------------------------|
| Frontend      | React (Vite)                                             |
| Backend       | FastAPI (Python)                                         |
| Database      | SQLite                                                    |
| AI Layer      | Google Gemini 2.5 Flash, via native function calling      |
| Styling       | Tailwind CSS utility classes                              |
| Markdown/Math | react-markdown, remark-math, rehype-katex (for LaTeX)     |

**Licensing note:** this project uses the Gemini API (`google-generativeai` Python SDK),
Google's officially documented client library, under a personal/developer API key
obtained from Google AI Studio. No third-party model weights or scraped datasets are
used. All other dependencies (FastAPI, React, axios, KaTeX, etc.) are open-source under
their respective MIT/BSD licenses — see each package's entry on PyPI/npm for details.

## 3. Core Features

- **Adaptive practice sessions** across 4 O/Level Maths topics, 40 curriculum-aligned questions.
- **Agentic error diagnosis** — the AI reviews a student's typed working line-by-line and
  classifies mistakes into Arithmetic, Procedural, Conceptual, or Careless.
- **Persistent, cross-session memory** — misconceptions are written to a real database
  table (`student_profile`), not just browser state, so they survive a page refresh or a
  new session days later.
- **Adaptive session start** — a new session's starting difficulty is recommended from
  the student's persistent profile instead of always defaulting to Level 1.
- **Reflection Reports** — an end-of-session AI summary of misconceptions addressed,
  improvement trend, and recommended next steps.
- **Educator / tuition-centre view** — a cohort-wide dashboard aggregating error patterns
  across all students, with a one-click AI-generated group insight for teachers.
- **No-repeat question logic** — the question bank excludes the just-seen question when
  serving the next one.

## 4. AI Agent Workflow (Open Category requirement)

Mentora's agent is implemented with **Gemini's native function-calling API in a real
multi-turn loop** — not a single prompt parsed as JSON. Every submission runs through five
stages:

**Observe → Diagnose → Decide → Act → Adapt**

1. **Observe** — the agent receives the question, the student's typed steps, their
   self-reported confidence, and the session's short-term memory buffer.
2. **Diagnose** — it checks the working line-by-line for mathematical validity.
3. **Decide & Act** — if an error exists, it *autonomously chooses* which tools to call,
   in what order, before reaching a final decision:
   - `update_student_profile` — writes the diagnosed error to persistent SQLite storage
     (mandatory before any final decision — this is how memory persists across sessions)
   - `fetch_worked_example` — optionally pulls a simpler example from the question bank
     to ground its explanation
   - `schedule_remedial_review` — books a spaced-repetition review if the same error
     category has now occurred 2+ times
   - A final decision tool: `fetch_next_question`, `trigger_intervention`, or
     `trigger_remedial_breakdown`
4. **Adapt** — the next session's starting difficulty and the end-of-session Reflection
   Report both read from the same persistent profile the agent has been writing to.

The full tool-call sequence, the model's internal reasoning, and its final decision
payload are all shown live in the app's "Agent Orchestrator Log" panel — nothing is
simulated or hardcoded to look agentic.

## 5. Project Structure

```
mentora/
├── backend/
│   ├── main.py           # FastAPI routes
│   ├── agent.py           # Gemini function-calling agent + tool layer
│   ├── seed_db.py          # Seeds the question bank
│   └── requirements.txt
├── frontend/
│   ├── index.html
│   └── src/
│       └── App.jsx         # Full UI: dashboard, tutor session, educator view
├── README.md
└── VIDEO_SCRIPT.md
```

## 6. Setup Instructions

### Backend

```bash
cd backend
pip install -r requirements.txt

# Create a .env file with your Gemini API key
echo "GEMINI_API_KEY=your_key_here" > .env

# Seed the question bank (safe to re-run — only touches the questions table)
python seed_db.py

# Start the API server
uvicorn main:app --reload --port 8000
```

The API will be available at `http://127.0.0.1:8000`.

Optional: add `MENTORA_DEMO_MODE=true` to `.env` to run the full UI flow with
deterministic mock responses and zero Gemini API calls — useful for rehearsing the demo
without using up the free-tier daily quota (20 requests/day on `gemini-2.5-flash`). Set
it back to `false` for real, live agent behavior.

### Frontend

```bash
cd frontend
npm install
npm install axios react-markdown remark-math rehype-katex katex
npm run dev
```

Open the printed local URL (typically `http://localhost:5173`) in your browser. The
frontend expects the backend running at `http://127.0.0.1:8000` (configurable via
`API_BASE` at the top of `App.jsx`).

## 7. Future Plans

- Add a second subject beyond O/Level Maths to demonstrate Mentora as a scalable,
  multi-subject agent platform rather than a single-subject app.
- Connect `fetch_worked_example` to a live Gemini call for dynamically generated
  scaffolding, instead of pulling a static example from the question bank.
- Build a reminder UI on top of the existing `review_schedule` table, which is currently
  written to but not yet surfaced to students.
- Add a lightweight student picker to the Educator view so a tuition centre can see
  named, per-student breakdowns rather than only cohort aggregates.

## 8. Pivots from the Original Proposal

The core proposal (five-stage agent loop, tool layer, persistent profile, reflection
reports) is implemented as originally scoped. One deliberate architectural change:

- **Single-prompt JSON parsing → Gemini native function calling.** An early version of
  the agent sent one prompt and parsed a single JSON response. This was changed to a real
  multi-turn tool-calling loop, because a single prompt-and-parse pattern does not
  demonstrate genuine agentic decision-making — visible, sequential tool orchestration
  does, and it's what the Open Category explicitly requires.

