"""
Analytics Agent
───────────────
Runs every 3 days.
Pulls scores from Supabase → generates a performance report via Groq.
"""

import json
from datetime import date
from groq import Groq
from db.supabase_client import get_scores_last_n_days, save_report
from config import GROQ_API_KEY, GROQ_MODEL, CATEGORIES, REPORT_EVERY_N_DAYS

client = Groq(api_key=GROQ_API_KEY)


def should_generate_report() -> bool:
    """Check if today is a report day (every N days from start)."""
    day_of_year = date.today().timetuple().tm_yday
    return day_of_year % REPORT_EVERY_N_DAYS == 0


def build_report_prompt(scores: list[dict]) -> str:
    scores_text = json.dumps(scores, indent=2, default=str)
    category_labels = {k: v["label"] for k, v in CATEGORIES.items()}

    return f"""
You are analyzing a student's AFCAT quiz performance over the last {REPORT_EVERY_N_DAYS} days.

SCORE DATA:
{scores_text}

CATEGORY LABELS:
{json.dumps(category_labels, indent=2)}

Write a concise performance report with:
1. Overall score trend (improving / declining / stable)
2. Best performing category
3. Worst performing category
4. Specific advice for weak areas
5. Motivational closing line

Keep it under 200 words. Be direct and specific.
"""


def generate_report() -> dict | None:
    """Pull last N days of scores and generate a report."""
    scores = get_scores_last_n_days(REPORT_EVERY_N_DAYS)

    if not scores:
        print("[Analytics] No scores found for the last period.")
        return None

    if len(scores) < REPORT_EVERY_N_DAYS:
        print(f"[Analytics] Only {len(scores)} day(s) of data, need {REPORT_EVERY_N_DAYS}.")
        # Still generate with available data

    print(f"[Analytics] Generating report from {len(scores)} session(s)...")

    prompt = build_report_prompt(scores)

    try:
        response = client.chat.completions.create(
            model=GROQ_MODEL,
            messages=[
                {"role": "system", "content": "You are a helpful AFCAT exam coach."},
                {"role": "user",   "content": prompt}
            ],
            temperature=0.5,
            max_tokens=512
        )

        report_text = response.choices[0].message.content.strip()

        # Compute summary stats
        overall_scores = [s["score_percent"] for s in scores if s.get("score_percent")]
        overall_avg    = round(sum(overall_scores) / len(overall_scores), 1) if overall_scores else 0

        # Best and worst category across all sessions
        cat_avgs = {}
        for cat in CATEGORIES:
            vals = [
                s["category_scores"].get(cat)
                for s in scores
                if s.get("category_scores") and s["category_scores"].get(cat) is not None
            ]
            cat_avgs[cat] = round(sum(vals) / len(vals), 1) if vals else 0

        best  = max(cat_avgs, key=cat_avgs.get)
        worst = min(cat_avgs, key=cat_avgs.get)

        # Trend: compare first half vs second half
        mid   = len(overall_scores) // 2 or 1
        first = sum(overall_scores[:mid]) / mid
        last  = sum(overall_scores[mid:]) / (len(overall_scores) - mid) if len(overall_scores) > mid else first
        trend = "improving" if last > first + 2 else ("declining" if last < first - 2 else "stable")

        today = date.today().isoformat()
        report = {
            "report_date":    today,
            "from_date":      scores[0]["date"],
            "to_date":        scores[-1]["date"],
            "overall_score":  overall_avg,
            "best_category":  best,
            "worst_category": worst,
            "trend":          trend,
            "report_text":    report_text
        }

        save_report(report)
        print(f"[Analytics] Report saved. Overall: {overall_avg}% | Trend: {trend}")
        return report

    except Exception as e:
        print(f"[Analytics] Error generating report: {e}")
        return None
