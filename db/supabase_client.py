from supabase import create_client, Client
from config import SUPABASE_URL, SUPABASE_KEY

# Single shared client
supabase: Client = create_client(SUPABASE_URL, SUPABASE_KEY)


# ── Sessions ──────────────────────────────────────────────────────────────────

def create_session(date: str) -> str:
    """Create a new quiz session for the given date. Returns session_id."""
    res = supabase.table("quiz_sessions").insert({"date": date}).execute()
    return res.data[0]["id"]


def get_session_by_date(date: str):
    res = supabase.table("quiz_sessions").select("*").eq("date", date).execute()
    return res.data[0] if res.data else None


# ── Questions ─────────────────────────────────────────────────────────────────

def insert_questions(questions: list[dict]) -> list[dict]:
    """Bulk insert generated questions. Returns inserted rows with IDs."""
    res = supabase.table("questions").insert(questions).execute()
    return res.data


def get_questions_by_session(session_id: str) -> list[dict]:
    res = supabase.table("questions").select("*").eq("session_id", session_id).execute()
    return res.data


# ── Answers ───────────────────────────────────────────────────────────────────

def save_answer(session_id: str, question_id: str, user_answer: str, is_correct: bool):
    supabase.table("user_answers").insert({
        "session_id":   session_id,
        "question_id":  question_id,
        "user_answer":  user_answer,
        "is_correct":   is_correct
    }).execute()


# ── Daily Scores ──────────────────────────────────────────────────────────────

def save_daily_score(session_id: str, date: str, total: int, correct: int, category_scores: dict):
    score_percent = round((correct / total) * 100, 2) if total > 0 else 0
    supabase.table("daily_scores").insert({
        "session_id":       session_id,
        "date":             date,
        "total_questions":  total,
        "correct_answers":  correct,
        "score_percent":    score_percent,
        "category_scores":  category_scores
    }).execute()


def get_scores_last_n_days(n: int) -> list[dict]:
    from datetime import date, timedelta
    since = (date.today() - timedelta(days=n)).isoformat()
    res = (supabase.table("daily_scores")
           .select("*")
           .gte("date", since)
           .order("date")
           .execute())
    return res.data


# ── Reports ───────────────────────────────────────────────────────────────────

def save_report(report: dict):
    supabase.table("reports").insert(report).execute()
