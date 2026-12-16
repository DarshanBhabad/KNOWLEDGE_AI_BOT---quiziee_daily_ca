"""
Scorer Agent
────────────
Evaluates user answers against correct answers.
Saves results to Supabase.
"""

from db.supabase_client import save_answer, save_daily_score
from config import CATEGORIES


def score_session(
    session_id: str,
    date: str,
    questions: list[dict],
    user_answers: dict  # { question_id: "A" / "B" / "C" / "D" }
) -> dict:
    """
    Score all answers for a session.
    Returns a score summary dict.
    """
    total   = 0
    correct = 0
    category_totals  = {cat: 0 for cat in CATEGORIES}
    category_correct = {cat: 0 for cat in CATEGORIES}

    for q in questions:
        q_id     = q["id"]
        expected = q["correct_answer"].upper()
        given    = user_answers.get(q_id, "").upper()
        category = q["category"]

        is_correct = (given == expected)
        total  += 1
        correct += int(is_correct)

        category_totals[category]  += 1
        category_correct[category] += int(is_correct)

        # Persist individual answer
        save_answer(session_id, q_id, given, is_correct)

    # Category score percentages
    category_scores = {}
    for cat in CATEGORIES:
        t = category_totals[cat]
        c = category_correct[cat]
        category_scores[cat] = round((c / t * 100), 1) if t > 0 else None

    # Save daily summary to Supabase
    save_daily_score(session_id, date, total, correct, category_scores)

    score_percent = round((correct / total * 100), 1) if total > 0 else 0

    summary = {
        "session_id":       session_id,
        "date":             date,
        "total":            total,
        "correct":          correct,
        "score_percent":    score_percent,
        "category_scores":  category_scores
    }

    print(f"[Scorer] Score: {correct}/{total} ({score_percent}%)")
    return summary
