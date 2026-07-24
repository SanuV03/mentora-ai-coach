import os
import json
import re
import sqlite3
from datetime import datetime, timedelta

import google.generativeai as genai
from dotenv import load_dotenv

load_dotenv()
genai.configure(api_key=os.getenv("GEMINI_API_KEY"))

DB_PATH = "mentora.db"


DEMO_MODE = os.getenv("MENTORA_DEMO_MODE", "false").lower() == "true"


def _get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def tool_update_student_profile(student_id: str, topic: str, error_category: str, misconception: str):
    """Profile Update Tool — writes a diagnosed error into the student's persistent,
    cross-session profile and returns the current dominant error pattern for this topic."""
    conn = _get_conn()
    cur = conn.cursor()
    now = datetime.utcnow().isoformat()

    cur.execute(
        "INSERT INTO interaction_log (student_id, topic, error_category, misconception, created_at) "
        "VALUES (?, ?, ?, ?, ?)",
        (student_id, topic, error_category, misconception, now),
    )

    cur.execute("SELECT id, error_count FROM student_profile WHERE student_id = ? AND topic = ?",
                (student_id, topic))
    row = cur.fetchone()
    if row:
        cur.execute(
            "UPDATE student_profile SET attempt_count = attempt_count + 1, error_count = error_count + 1, "
            "last_error_category = ?, last_updated = ? WHERE id = ?",
            (error_category, now, row["id"]),
        )
    else:
        cur.execute(
            "INSERT INTO student_profile (student_id, topic, attempt_count, error_count, "
            "last_error_category, last_updated) VALUES (?, ?, 1, 1, ?, ?)",
            (student_id, topic, error_category, now),
        )
    conn.commit()

    cur.execute(
        "SELECT error_category, COUNT(*) as freq FROM interaction_log "
        "WHERE student_id = ? AND topic = ? GROUP BY error_category ORDER BY freq DESC LIMIT 1",
        (student_id, topic),
    )
    dominant = cur.fetchone()

    cur.execute(
        "SELECT COUNT(*) as c FROM interaction_log WHERE student_id = ? AND topic = ? AND error_category = ?",
        (student_id, topic, error_category),
    )
    same_category_count = cur.fetchone()["c"]

    conn.close()
    return {
        "status": "profile_updated",
        "dominant_error_pattern": dominant["error_category"] if dominant else error_category,
        "times_this_error_category_seen": same_category_count,
    }


def tool_fetch_worked_example(topic: str):
    """Question Bank Tool (scaffolding mode) — pulls a simpler, difficulty-1 example
    from the same topic so the explanation can be grounded in a concrete case."""
    conn = _get_conn()
    cur = conn.cursor()
    cur.execute(
        "SELECT question_text, correct_answer FROM questions WHERE topic = ? AND difficulty = 1 "
        "ORDER BY RANDOM() LIMIT 1",
        (topic,),
    )
    row = cur.fetchone()
    conn.close()
    if not row:
        return {"status": "no_example_found"}
    return {"status": "ok", "example_question": row["question_text"], "example_answer": row["correct_answer"]}


def tool_schedule_remedial_review(student_id: str, topic: str, days_from_now: int):
    """Scheduler Tool — books a spaced-repetition style review when a misconception recurs."""
    conn = _get_conn()
    cur = conn.cursor()
    review_date = (datetime.utcnow() + timedelta(days=days_from_now)).isoformat()
    cur.execute(
        "INSERT INTO review_schedule (student_id, topic, review_date, created_at) VALUES (?, ?, ?, ?)",
        (student_id, topic, review_date, datetime.utcnow().isoformat()),
    )
    conn.commit()
    conn.close()
    return {"status": "scheduled", "review_date": review_date}


LOCAL_TOOL_MAP = {
    "update_student_profile": tool_update_student_profile,
    "fetch_worked_example": tool_fetch_worked_example,
    "schedule_remedial_review": tool_schedule_remedial_review,
}

FINAL_TOOLS = {"fetch_next_question", "trigger_intervention", "trigger_remedial_breakdown"}


# ============================================================
# TOOL DECLARATIONS (given to Gemini's native function calling)
# ============================================================

TOOLS = [
    {
        "function_declarations": [
            {
                "name": "update_student_profile",
                "description": (
                    "Persist a diagnosed error to the student's long-term, cross-session profile. "
                    "Call this immediately after diagnosing ANY mistake, before making a final decision."
                ),
                "parameters": {
                    "type": "object",
                    "properties": {
                        "student_id": {"type": "string"},
                        "topic": {"type": "string"},
                        "error_category": {
                            "type": "string",
                            "enum": ["Arithmetic", "Procedural", "Conceptual", "Careless"],
                        },
                        "misconception": {"type": "string"},
                    },
                    "required": ["student_id", "topic", "error_category", "misconception"],
                },
            },
            {
                "name": "fetch_worked_example",
                "description": (
                    "Retrieve a simpler worked example from the question bank on the same topic, "
                    "to ground an explanation in a concrete scaffolded case."
                ),
                "parameters": {
                    "type": "object",
                    "properties": {"topic": {"type": "string"}},
                    "required": ["topic"],
                },
            },
            {
                "name": "schedule_remedial_review",
                "description": (
                    "Book a future spaced-repetition review. Only call this when the profile shows "
                    "the SAME error category occurring 2 or more times."
                ),
                "parameters": {
                    "type": "object",
                    "properties": {
                        "student_id": {"type": "string"},
                        "topic": {"type": "string"},
                        "days_from_now": {"type": "integer"},
                    },
                    "required": ["student_id", "topic", "days_from_now"],
                },
            },
            {
                "name": "fetch_next_question",
                "description": "FINAL DECISION: the student's logic and answer are fully correct. Advance them.",
                "parameters": {"type": "object", "properties": {}},
            },
            {
                "name": "trigger_intervention",
                "description": "FINAL DECISION: a first-time or isolated error. Deliver one targeted explanation.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "error_category": {
                            "type": "string",
                            "enum": ["Arithmetic", "Procedural", "Conceptual", "Careless"],
                        },
                        "identified_misconception": {"type": "string"},
                        "custom_explanation": {"type": "string"},
                        "confidence_mismatch_detected": {"type": "boolean"},
                        "psychological_note": {"type": "string"},
                    },
                    "required": [
                        "error_category",
                        "identified_misconception",
                        "custom_explanation",
                        "confidence_mismatch_detected",
                        "psychological_note",
                    ],
                },
            },
            {
                "name": "trigger_remedial_breakdown",
                "description": (
                    "FINAL DECISION: the profile shows a REPEATED misconception (2+ prior occurrences of "
                    "the same error category). Deliver a multi-step remedial plan instead of a single explanation."
                ),
                "parameters": {
                    "type": "object",
                    "properties": {
                        "error_category": {
                            "type": "string",
                            "enum": ["Arithmetic", "Procedural", "Conceptual", "Careless"],
                        },
                        "identified_misconception": {"type": "string"},
                        "custom_explanation": {"type": "string"},
                        "recommended_action_plan": {"type": "string"},
                        "confidence_mismatch_detected": {"type": "boolean"},
                        "psychological_note": {"type": "string"},
                    },
                    "required": [
                        "error_category",
                        "identified_misconception",
                        "custom_explanation",
                        "recommended_action_plan",
                        "confidence_mismatch_detected",
                        "psychological_note",
                    ],
                },
            },
        ]
    }
]


SYSTEM_PROMPT = """
You are Mentora, an autonomous Agentic AI Math Coach for Sri Lankan O/Level Mathematics students.

You operate every turn through five stages: OBSERVE -> DIAGNOSE -> DECIDE -> ACT -> ADAPT.

Rules:
1. OBSERVE: read the question, the student's typed steps, their self-reported confidence, and the
   session buffer of past attempts this browser session.
2. DIAGNOSE: check the student's steps line-by-line for mathematical validity.
3. If the steps and final answer are fully correct, call the final decision `fetch_next_question`
   immediately. Do not call any other tool.
4. If there is an error:
   a. First call `update_student_profile` with the diagnosed error_category and misconception.
      This is mandatory before any final decision — it is how memory persists across sessions.
   b. Optionally call `fetch_worked_example` if a concrete scaffolded example would strengthen
      your explanation.
   c. If the `update_student_profile` result shows `times_this_error_category_seen` >= 2, call
      `schedule_remedial_review`, then finish with the final decision `trigger_remedial_breakdown`.
   d. Otherwise finish with the final decision `trigger_intervention`.
5. PSYCHOLOGICAL CALIBRATION: flag mismatches such as High Confidence + Conceptual Error
   (unconscious misconception) or Low Confidence + correct logic (imposter syndrome) in
   `psychological_note`.
6. Every `custom_explanation` must use Markdown with LaTeX ($...$ inline, $$...$$ block) and a
   double newline between steps.
7. You must always end the turn by calling exactly one of the three final-decision tools:
   fetch_next_question, trigger_intervention, or trigger_remedial_breakdown.
"""


def analyze_student_logic(student_id: str, topic: str, question_text: str, student_steps: str,
                           confidence_level: str, session_history: list):
    if DEMO_MODE:
        return _demo_analysis(student_steps)

    model = genai.GenerativeModel(
        model_name="gemini-2.5-flash",
        system_instruction=SYSTEM_PROMPT,
        tools=TOOLS,
    )

    history_summary = json.dumps(session_history) if session_history else "No prior attempts in this session's buffer."

    opening_message = f"""
    Student ID: {student_id}
    Topic: {topic}
    Question: {question_text}
    Student's typed steps: {student_steps}
    Self-reported confidence: {confidence_level}
    Active session buffer (this browser session only): {history_summary}

    Begin your OBSERVE -> DIAGNOSE -> DECIDE -> ACT -> ADAPT cycle now.
    """

    chat = model.start_chat()
    trace = []

    try:
        response = chat.send_message(opening_message)

        for _ in range(6):  # safety cap on agentic tool-calling turns
            parts = response.candidates[0].content.parts
            function_calls = [p.function_call for p in parts if p.function_call]

            if not function_calls:
                break

            final_call = None
            tool_response_parts = []

            for fc in function_calls:
                name = fc.name
                args = dict(fc.args)
                trace.append({"tool": name, "arguments": args})

                if name in FINAL_TOOLS:
                    final_call = {"tool_called": name, "arguments": args}
                    continue

                fn = LOCAL_TOOL_MAP.get(name)
                result = fn(**args) if fn else {"status": "unknown_tool"}
                trace[-1]["result"] = result
                tool_response_parts.append(
                    genai.protos.Part(function_response=genai.protos.FunctionResponse(name=name, response=result))
                )

            if final_call:
                return {
                    "agent_thought_process": _extract_text(response),
                    "session_memory_insight": _summarize_trace(trace),
                    "decision": "Action Executed",
                    "tool_called": final_call["tool_called"],
                    "arguments": final_call["arguments"],
                    "agent_trace": trace,
                }

            response = chat.send_message(tool_response_parts)

        return _fallback("Agent did not reach a final decision within the tool-call budget.")

    except Exception as e:
        return _fallback(str(e))


def _extract_text(response):
    texts = [p.text for p in response.candidates[0].content.parts if getattr(p, "text", None)]
    joined = " ".join(t.strip() for t in texts if t.strip())
    return joined or "Reviewed the student's working line by line and cross-checked the persistent profile."


def _summarize_trace(trace):
    tool_names = [t["tool"] for t in trace]
    if "schedule_remedial_review" in tool_names:
        return "Recurring misconception detected in the persistent profile — a spaced-repetition review has been scheduled."
    if "update_student_profile" in tool_names:
        return "A new data point was written to the student's long-term profile for this topic."
    return "No errors this round — the session buffer shows steady progress."


def generate_reflection_report(student_id: str, topic: str, session_history: list, profile: dict):
    """Implements the proposal's 'Reflection Reports' feature: an end-of-session
    summary highlighting misconceptions found, interventions used, improvement,
    and recommended next actions — synthesised from BOTH the short-term session
    buffer and the long-term persistent profile."""
    if DEMO_MODE:
        return {
            "session_summary": "[DEMO MODE] You worked through several questions this session with a mix of correct answers and a recurring sign-error slip.",
            "misconceptions_addressed": ["[DEMO MODE] Sign errors when moving terms across the equals sign"],
            "improvement_trend": "[DEMO MODE] Improving — the same error appeared less often as the session went on.",
            "recommended_next_steps": "[DEMO MODE] Review 3 practice problems focused on rearranging equations, then retry this topic at Level 2.",
        }

    model = genai.GenerativeModel(
        model_name="gemini-2.5-flash",
        generation_config={"response_mime_type": "application/json"},
    )

    prompt = f"""
    You are Mentora's end-of-session reflection module for student {student_id} on topic "{topic}".

    Persistent, cross-session profile for this topic: {json.dumps(profile)}
    This session's buffer of attempts: {json.dumps(session_history)}

    Write a short, encouraging but honest reflection report for the student. Return ONLY valid JSON
    matching this schema, no markdown fences:
    {{
      "session_summary": "2-3 sentence plain-language summary of how the session went.",
      "misconceptions_addressed": ["short phrase per distinct misconception seen this session"],
      "improvement_trend": "One of: 'Improving', 'Steady', 'Needs Reinforcement' — plus a one-sentence justification.",
      "recommended_next_steps": "2-3 concrete, specific next actions for the student."
    }}
    """

    try:
        response = model.generate_content(prompt)
        return json.loads(response.text)
    except Exception as e:
        message = str(e)
        if _is_quota_error(message):
            retry_seconds = _parse_retry_seconds(message) or 60
            return {
                "session_summary": f"Mentora's AI quota for today has been used up. Please wait about {retry_seconds} seconds and try again.",
                "misconceptions_addressed": [],
                "improvement_trend": "Unavailable — quota exceeded, not a reflection of performance.",
                "recommended_next_steps": "Wait for the quota to reset, or set MENTORA_DEMO_MODE=true in .env to rehearse without calling the API.",
            }
        return {
            "session_summary": "Unable to generate a reflection report right now due to a technical error.",
            "misconceptions_addressed": [],
            "improvement_trend": "Unknown.",
            "recommended_next_steps": "Please try ending the session again in a moment.",
        }


def generate_cohort_insight(stats: dict):
    """Educator/tuition-centre feature: turns the aggregated cohort statistics
    (across ALL students, not just one) into a plain-language insight and a
    recommended group action. This is a single, teacher-triggered call — not
    per-question — so it barely touches the daily quota."""
    if DEMO_MODE:
        return {
            "headline_insight": "[DEMO MODE] Across the cohort, Procedural errors dominate in Algebra and Fractions, while Geometry shows mostly Conceptual gaps.",
            "recommended_group_action": "[DEMO MODE] Run a 15-minute group refresher on rearranging equations before the next algebra assignment, and a worked-example session on circle theorems for geometry.",
        }

    model = genai.GenerativeModel(
        model_name="gemini-2.5-flash",
        generation_config={"response_mime_type": "application/json"},
    )

    prompt = f"""
    You are Mentora's educator-facing analytics module for a tuition centre / school.

    Aggregated cohort statistics across all enrolled students: {json.dumps(stats)}

    Write a short, actionable insight for a teacher. Return ONLY valid JSON matching this
    schema, no markdown fences:
    {{
      "headline_insight": "1-2 sentences naming the most significant pattern across the cohort (which topics/error categories are most common, any topic that stands out).",
      "recommended_group_action": "One concrete, schedulable group intervention a teacher could run this week in response."
    }}
    """

    try:
        response = model.generate_content(prompt)
        return json.loads(response.text)
    except Exception as e:
        message = str(e)
        if _is_quota_error(message):
            retry_seconds = _parse_retry_seconds(message) or 60
            return {
                "headline_insight": f"Mentora's AI quota for today has been used up. Please wait about {retry_seconds} seconds and try again.",
                "recommended_group_action": "Wait for the quota to reset, or set MENTORA_DEMO_MODE=true in .env to rehearse without calling the API.",
            }
        return {
            "headline_insight": "Unable to generate a cohort insight right now due to a technical error.",
            "recommended_group_action": "Please try again in a moment.",
        }


def _is_quota_error(message: str) -> bool:
    lowered = message.lower()
    return "429" in message or "resourceexhausted" in lowered or "quota" in lowered


def _parse_retry_seconds(message: str):
    match = re.search(r"retry_delay\s*{\s*seconds:\s*(\d+)", message)
    return int(match.group(1)) if match else None


def _fallback(error_message: str):
    if _is_quota_error(error_message):
        retry_seconds = _parse_retry_seconds(error_message) or 60
        return {
            "error_message": (
                f"Mentora's AI quota for today has been used up. Please wait about {retry_seconds} "
                "seconds and try again, or set MENTORA_DEMO_MODE=true in .env to rehearse without "
                "calling the API."
            ),
            "agent_thought_process": "The Gemini free-tier daily request quota has been reached for this project.",
            "session_memory_insight": "No new data was written to the profile this turn — nothing was diagnosed.",
            "decision": "Quota Exceeded",
            "tool_called": None,
            "arguments": None,
            "agent_trace": [],
            "rate_limited": True,
            "retry_after_seconds": retry_seconds,
        }

    return {
        "error_message": "A technical error interrupted grading — please wait a few seconds and try submitting again.",
        "agent_thought_process": "The engine hit an unexpected error while processing this submission.",
        "session_memory_insight": "Unable to complete the tool-calling loop.",
        "decision": "System Exception",
        "tool_called": None,
        "arguments": None,
        "agent_trace": [],
        "rate_limited": False,
    }


def _demo_analysis(student_steps: str):
    """Deterministic, zero-API-call mock used when MENTORA_DEMO_MODE=true.
    Alternates outcomes based on input length so a rehearsal run still shows
    off both the success path and the intervention path realistically."""
    is_correct = len(student_steps.strip()) % 2 == 0

    if is_correct:
        return {
            "agent_thought_process": "[DEMO MODE] Verified each line of working against the expected method; no arithmetic or logic errors found.",
            "session_memory_insight": "[DEMO MODE] No errors this round — session buffer shows steady progress.",
            "decision": "Action Executed",
            "tool_called": "fetch_next_question",
            "arguments": {},
            "agent_trace": [{"tool": "fetch_next_question", "arguments": {}}],
            "rate_limited": False,
        }

    return {
        "agent_thought_process": "[DEMO MODE] Line 2 shows a sign error when moving a term across the equals sign.",
        "session_memory_insight": "[DEMO MODE] A new data point was written to the student's long-term profile for this topic.",
        "decision": "Action Executed",
        "tool_called": "trigger_intervention",
        "arguments": {
            "error_category": "Procedural",
            "identified_misconception": "[DEMO MODE] Sign was not flipped when a term was moved across the equals sign.",
            "custom_explanation": (
                "When a term crosses the equals sign, its sign flips.\n\n"
                "For example: $$x + 5 = 12$$ becomes $$x = 12 - 5$$\n\n"
                "Try re-checking the step where a term changed sides."
            ),
            "confidence_mismatch_detected": False,
            "psychological_note": "[DEMO MODE] No significant confidence mismatch detected.",
            "recommended_action_plan": None,
        },
        "agent_trace": [
            {"tool": "update_student_profile", "arguments": {"error_category": "Procedural"},
             "result": {"status": "profile_updated", "times_this_error_category_seen": 1}},
            {"tool": "trigger_intervention", "arguments": {}},
        ],
        "rate_limited": False,
    }