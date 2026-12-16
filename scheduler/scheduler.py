"""
Scheduler
─────────
Runs the LangGraph quiz pipeline every day at 8 AM.
Uses APScheduler with a background thread scheduler.
"""

from apscheduler.schedulers.blocking import BlockingScheduler
from apscheduler.triggers.cron import CronTrigger
from datetime import datetime
from config import QUIZ_HOUR, QUIZ_MINUTE


def run_daily_quiz():
    """Entry point called by the scheduler at 8 AM."""
    print(f"\n[Scheduler] ⏰ Triggered at {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

    # Import here to avoid circular imports at module load time
    from graph.quiz_graph import quiz_graph
    from graph.quiz_graph import QuizState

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

    try:
        final_state = quiz_graph.invoke(initial_state)
        print(f"[Scheduler] ✅ Quiz done. Score: {final_state.get('score', {})}")
    except Exception as e:
        print(f"[Scheduler] ❌ Error running quiz graph: {e}")
        raise


def start_scheduler():
    scheduler = BlockingScheduler(timezone="Asia/Kolkata")  # IST

    scheduler.add_job(
        run_daily_quiz,
        trigger=CronTrigger(hour=QUIZ_HOUR, minute=QUIZ_MINUTE),
        id="daily_quiz",
        name="AFCAT Daily Quiz",
        replace_existing=True
    )

    print(f"[Scheduler] 🕗 Scheduled for {QUIZ_HOUR:02d}:{QUIZ_MINUTE:02d} IST every day")
    print("[Scheduler] Press Ctrl+C to stop.\n")

    try:
        scheduler.start()
    except (KeyboardInterrupt, SystemExit):
        print("\n[Scheduler] Stopped.")


if __name__ == "__main__":
    start_scheduler()
