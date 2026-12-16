"""
main.py — Entry Point
─────────────────────
Run modes:
  python main.py              → start scheduler (8 AM daily)
  python main.py --now        → run quiz pipeline immediately (for testing)
  python main.py --bot        → start Telegram bot only (for receiving answers)
  python main.py --ingest     → ingest PYQ PDFs into ChromaDB
  python main.py --report     → generate and send 3-day report now
"""

import sys


def run_scheduler():
    from scheduler.scheduler import start_scheduler
    # Run the bot in a background thread while scheduler runs
    import threading
    from bot.telegram_bot import run_bot
    bot_thread = threading.Thread(target=run_bot, daemon=True)
    bot_thread.start()
    start_scheduler()


def run_now():
    """Run the full quiz pipeline immediately — useful for testing."""
    print("[Main] Running quiz pipeline now...")
    from graph.quiz_graph import quiz_graph, QuizState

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
    print(f"\n[Main] Done!")
    print(f"  Session: {final_state['session_id']}")
    print(f"  Score:   {final_state['score']}")


def run_bot_only():
    from bot.telegram_bot import run_bot
    run_bot()


def run_ingest():
    from ingestion.embedder import ingest_pyqs
    ingest_pyqs()


def run_report():
    from agents.analytics import generate_report
    from bot.telegram_bot import send_report
    report = generate_report()
    if report:
        send_report(report)
        print("[Main] Report sent.")
    else:
        print("[Main] No report generated.")


if __name__ == "__main__":
    args = sys.argv[1:]

    if "--now" in args:
        run_now()
    elif "--bot" in args:
        run_bot_only()
    elif "--ingest" in args:
        run_ingest()
    elif "--report" in args:
        run_report()
    else:
        run_scheduler()
