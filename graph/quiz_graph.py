"""
LangGraph — AFCAT Quiz Agent Graph
────────────────────────────────────
Nodes:
  1. fetch_news_node        → fetch articles for all categories
  2. generate_quiz_node     → RAG + LLM → questions
  3. deliver_quiz_node      → send questions via Telegram
  4. collect_answers_node   → wait for user answers (handled by bot)
  5. score_node             → evaluate and save scores
  6. analytics_node         → generate 3-day report (conditional)

State flows through every node and carries all data.
"""

from typing import TypedDict, Annotated
from datetime import date
from langgraph.graph import StateGraph, END

from agents.news_fetcher   import fetch_all_news
from agents.quiz_generator import generate_all_questions
from agents.scorer         import score_session
from agents.analytics      import generate_report, should_generate_report
from db.supabase_client    import (
    create_session, insert_questions, get_questions_by_session
)
from bot.telegram_bot      import send_quiz, send_report


# ── State ─────────────────────────────────────────────────────────────────────

class QuizState(TypedDict):
    session_id:   str
    date:         str
    raw_news:     dict          # { category: [articles] }
    questions:    list[dict]    # generated questions with IDs
    user_answers: dict          # { question_id: answer }
    score:        dict          # score summary
    report:       dict | None   # 3-day report if applicable
    error:        str | None


# ── Node Functions ─────────────────────────────────────────────────────────────

def fetch_news_node(state: QuizState) -> QuizState:
    print("\n[Graph] ▶ fetch_news_node")
    today = date.today().isoformat()

    # Create a new session in Supabase
    session_id = create_session(today)

    raw_news = fetch_all_news()

    return {
        **state,
        "session_id": session_id,
        "date":       today,
        "raw_news":   raw_news,
        "error":      None
    }


def generate_quiz_node(state: QuizState) -> QuizState:
    print("\n[Graph] ▶ generate_quiz_node")
    session_id = state["session_id"]
    raw_news   = state["raw_news"]

    # Generate questions using RAG + Groq
    questions = generate_all_questions(raw_news, session_id)

    if not questions:
        return {**state, "error": "No questions generated"}

    # Save questions to Supabase (attaches IDs)
    saved_questions = insert_questions(questions)

    return {**state, "questions": saved_questions}


def deliver_quiz_node(state: QuizState) -> QuizState:
    print("\n[Graph] ▶ deliver_quiz_node")
    questions = state["questions"]

    # Send quiz to Telegram — bot handles answer collection
    send_quiz(questions, state["date"])

    return state


def collect_answers_node(state: QuizState) -> QuizState:
    """
    Answers are collected asynchronously by the Telegram bot.
    The bot writes answers to Supabase as users respond.
    This node retrieves those answers from Supabase.
    
    In practice, this node would wait (e.g. 2 hours) then pull answers.
    For now it reads whatever is in the DB at run time.
    """
    print("\n[Graph] ▶ collect_answers_node")
    from db.supabase_client import supabase

    session_id = state["session_id"]

    res = (supabase.table("user_answers")
           .select("question_id, user_answer")
           .eq("session_id", session_id)
           .execute())

    user_answers = {row["question_id"]: row["user_answer"] for row in res.data}
    print(f"[Graph] Collected {len(user_answers)} answers")

    return {**state, "user_answers": user_answers}


def score_node(state: QuizState) -> QuizState:
    print("\n[Graph] ▶ score_node")
    score = score_session(
        session_id=state["session_id"],
        date=state["date"],
        questions=state["questions"],
        user_answers=state["user_answers"]
    )
    return {**state, "score": score}


def analytics_node(state: QuizState) -> QuizState:
    print("\n[Graph] ▶ analytics_node")
    report = generate_report()
    if report:
        send_report(report)
    return {**state, "report": report}


# ── Conditional Edge ───────────────────────────────────────────────────────────

def should_run_analytics(state: QuizState) -> str:
    """After scoring, decide if today is a report day."""
    if should_generate_report():
        print("[Graph] → Routing to analytics_node")
        return "analytics"
    print("[Graph] → Routing to END")
    return "end"


# ── Build Graph ────────────────────────────────────────────────────────────────

def build_graph():
    graph = StateGraph(QuizState)

    # Register nodes
    graph.add_node("fetch_news",       fetch_news_node)
    graph.add_node("generate_quiz",    generate_quiz_node)
    graph.add_node("deliver_quiz",     deliver_quiz_node)
    graph.add_node("collect_answers",  collect_answers_node)
    graph.add_node("score",            score_node)
    graph.add_node("analytics",        analytics_node)

    # Linear edges
    graph.set_entry_point("fetch_news")
    graph.add_edge("fetch_news",      "generate_quiz")
    graph.add_edge("generate_quiz",   "deliver_quiz")
    graph.add_edge("deliver_quiz",    "collect_answers")
    graph.add_edge("collect_answers", "score")

    # Conditional edge after scoring
    graph.add_conditional_edges(
        "score",
        should_run_analytics,
        {
            "analytics": "analytics",
            "end":       END
        }
    )

    graph.add_edge("analytics", END)

    return graph.compile()


# Compiled graph (import this in main.py and scheduler)
quiz_graph = build_graph()


if __name__ == "__main__":
    # Run the full graph manually for testing
    initial_state: QuizState = {
        "session_id":   "",
        "date":         "",
        "raw_news":     {},
        "questions":    [],
        "user_answers": {},
        "score":        {},
        "report":       None,
        "error":        None
    }

    final_state = quiz_graph.invoke(initial_state)
    print("\n[Graph] Final state:")
    print(f"  Date:    {final_state['date']}")
    print(f"  Session: {final_state['session_id']}")
    print(f"  Score:   {final_state['score']}")
