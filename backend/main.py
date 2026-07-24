import sqlite3
from typing import Optional

from fastapi import FastAPI, Query, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from agent import analyze_student_logic, generate_reflection_report, generate_cohort_insight

app = FastAPI(title="Mentora Core Engine")

TOPICS = ["algebra", "fractions", "geometry", "indices"]

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

DB_PATH = "mentora.db"


def get_db_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


@app.on_event("startup")
def init_tables():
    """Creates the persistent-memory tables if they don't already exist.
    (Separate from seed_db.py, which only seeds the question bank, so
    re-running the seed script never wipes a student's history.)"""
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS student_profile (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id TEXT NOT NULL,
            topic TEXT NOT NULL,
            attempt_count INTEGER DEFAULT 0,
            error_count INTEGER DEFAULT 0,
            last_error_category TEXT,
            last_updated TEXT,
            UNIQUE(student_id, topic)
        )
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS interaction_log (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id TEXT NOT NULL,
            topic TEXT NOT NULL,
            error_category TEXT,
            misconception TEXT,
            created_at TEXT
        )
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS review_schedule (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id TEXT NOT NULL,
            topic TEXT NOT NULL,
            review_date TEXT,
            created_at TEXT
        )
    """)
    conn.commit()
    conn.close()


class AnalysisRequest(BaseModel):
    student_id: str
    topic: str
    question_text: str
    student_steps: str
    confidence: str
    session_history: list = []


class ReflectionRequest(BaseModel):
    student_id: str
    topic: str
    session_history: list = []


def _fetch_question(topic: str, difficulty: int, exclude_id: Optional[int] = None):
    conn = get_db_connection()
    cursor = conn.cursor()

    question = None
    if exclude_id is not None:
        cursor.execute(
            "SELECT id, topic, difficulty, question_text, correct_answer FROM questions "
            "WHERE topic = ? AND difficulty = ? AND id != ? ORDER BY RANDOM() LIMIT 1",
            (topic, difficulty, exclude_id),
        )
        question = cursor.fetchone()

    if not question:
        cursor.execute(
            "SELECT id, topic, difficulty, question_text, correct_answer FROM questions "
            "WHERE topic = ? AND difficulty = ? ORDER BY RANDOM() LIMIT 1",
            (topic, difficulty),
        )
        question = cursor.fetchone()

    if not question:
        cursor.execute(
            "SELECT id, topic, difficulty, question_text, correct_answer FROM questions WHERE topic = ? LIMIT 1",
            (topic,),
        )
        question = cursor.fetchone()

    conn.close()
    return dict(question) if question else None


def _recommend_difficulty(student_id: str, topic: str):
    """ADAPT stage, applied at session-start: reads the persistent profile and
    recommends a starting difficulty instead of always defaulting to Level 1."""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT attempt_count, error_count FROM student_profile WHERE student_id = ? AND topic = ?",
        (student_id, topic),
    )
    row = cursor.fetchone()
    conn.close()

    if not row or row["attempt_count"] == 0:
        return 1, "No prior history on this topic — starting at Level 1 to establish a baseline."

    error_rate = row["error_count"] / row["attempt_count"]
    if error_rate > 0.5:
        return 1, f"Past error rate on this topic is {round(error_rate * 100)}% — starting at Level 1 to rebuild fundamentals."
    if error_rate < 0.2 and row["attempt_count"] >= 3:
        return 3, f"Strong track record on this topic ({round((1 - error_rate) * 100)}% success) — starting at Level 3."
    return 2, f"Moderate track record on this topic ({round((1 - error_rate) * 100)}% success) — starting at Level 2."


@app.get("/api/questions/next")
def get_next_question(
    difficulty: int = Query(1, ge=1, le=3),
    topic: str = Query("algebra"),
    exclude_id: Optional[int] = Query(None, description="Question id to avoid repeating"),
):
    question = _fetch_question(topic, difficulty, exclude_id)
    if not question:
        raise HTTPException(status_code=404, detail="No questions seeded for this topic pool yet.")
    return question


@app.get("/api/session/start")
def start_session(
    student_id: str = Query(...),
    topic: str = Query(...),
):
    """ADAPT-on-entry: recommends a starting difficulty from the persistent
    profile (instead of always Level 1) and returns the first question in
    one round trip."""
    recommended_difficulty, reasoning = _recommend_difficulty(student_id, topic)
    question = _fetch_question(topic, recommended_difficulty)
    if not question:
        raise HTTPException(status_code=404, detail="No questions seeded for this topic pool yet.")
    return {
        "question": question,
        "recommended_difficulty": recommended_difficulty,
        "reasoning": reasoning,
    }


@app.get("/api/profile/all/{student_id}")
def get_all_profiles(student_id: str):
    """Powers the dashboard mastery cards — one row per topic, including
    topics never attempted (shown as 0 attempts)."""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT topic, attempt_count, error_count, last_error_category, last_updated "
        "FROM student_profile WHERE student_id = ?",
        (student_id,),
    )
    rows = {r["topic"]: dict(r) for r in cursor.fetchall()}
    conn.close()

    result = []
    for topic in TOPICS:
        if topic in rows:
            result.append(rows[topic])
        else:
            result.append({
                "topic": topic, "attempt_count": 0, "error_count": 0,
                "last_error_category": None, "last_updated": None,
            })
    return result


@app.get("/api/profile/{student_id}/{topic}")
def get_profile(student_id: str, topic: str):
    """Exposes the persistent, cross-session profile — used by the frontend to
    show the student (and the judges) that memory survives a page refresh."""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT student_id, topic, attempt_count, error_count, last_error_category, last_updated "
        "FROM student_profile WHERE student_id = ? AND topic = ?",
        (student_id, topic),
    )
    row = cursor.fetchone()

    cursor.execute(
        "SELECT review_date FROM review_schedule WHERE student_id = ? AND topic = ? "
        "ORDER BY created_at DESC LIMIT 1",
        (student_id, topic),
    )
    review = cursor.fetchone()
    conn.close()

    if not row:
        profile = {"student_id": student_id, "topic": topic, "attempt_count": 0, "error_count": 0,
                    "last_error_category": None, "last_updated": None}
    else:
        profile = dict(row)

    profile["next_scheduled_review"] = review["review_date"] if review else None
    return profile


@app.post("/api/agent/analyze")
def analyze_submission(payload: AnalysisRequest):
    result = analyze_student_logic(
        student_id=payload.student_id,
        topic=payload.topic,
        question_text=payload.question_text,
        student_steps=payload.student_steps,
        confidence_level=payload.confidence,
        session_history=payload.session_history,
    )
    return result


@app.post("/api/session/reflection")
def session_reflection(payload: ReflectionRequest):
    """Implements the proposal's 'Reflection Reports' feature: called when the
    student ends a session, synthesising the session buffer with the
    persistent profile into a summary + recommended next steps."""
    profile = get_profile(payload.student_id, payload.topic)
    report = generate_reflection_report(
        student_id=payload.student_id,
        topic=payload.topic,
        session_history=payload.session_history,
        profile=profile,
    )
    return report


# ============================================================
# EDUCATOR / TUITION-CENTRE VIEW

# ============================================================

def _compute_cohort_stats():
    conn = get_db_connection()
    cur = conn.cursor()

    cur.execute("SELECT COUNT(DISTINCT student_id) as c FROM student_profile")
    total_students = cur.fetchone()["c"]

    cur.execute("SELECT COUNT(*) as c FROM interaction_log")
    total_interactions = cur.fetchone()["c"]

    cur.execute("""
        SELECT topic, error_category, COUNT(*) as freq
        FROM interaction_log
        GROUP BY topic, error_category
        ORDER BY topic, freq DESC
    """)
    breakdown = {}
    for r in cur.fetchall():
        breakdown.setdefault(r["topic"], []).append({"error_category": r["error_category"], "count": r["freq"]})

    cur.execute("""
        SELECT misconception, COUNT(*) as freq FROM interaction_log
        WHERE misconception IS NOT NULL
        GROUP BY misconception ORDER BY freq DESC LIMIT 5
    """)
    top_misconceptions = [dict(r) for r in cur.fetchall()]

    conn.close()
    return {
        "total_students": total_students,
        "total_interactions": total_interactions,
        "topic_breakdown": breakdown,
        "top_misconceptions": top_misconceptions,
    }


@app.get("/api/educator/insights")
def educator_insights():
    """Raw aggregate stats — powers the bar charts on the Educator view.
    No LLM call here, so it costs nothing against the daily quota."""
    return _compute_cohort_stats()


@app.post("/api/educator/cohort-insight")
def educator_cohort_insight():
    """The one LLM call on the Educator view — teacher-triggered, not
    per-question, so it barely touches the quota even on the free tier."""
    stats = _compute_cohort_stats()
    return generate_cohort_insight(stats)