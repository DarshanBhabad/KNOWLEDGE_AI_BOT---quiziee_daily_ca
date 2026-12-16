"""
main.py — Entry Point
─────────────────────
Run modes:
  python main.py              → start scheduler + bot + health server (production)
  python main.py --now        → run quiz pipeline immediately (for testing)
  python main.py --bot        → start Telegram bot only
  python main.py --ingest     → ingest PYQ PDFs into ChromaDB
  python main.py --report     → generate and send 3-day report now

On Render free tier (web service):
  - A tiny HTTP server runs on PORT (default 8000)
  - GET /health returns 200 → Render keeps the service alive
  - UptimeRobot pings /health every 5 min → prevents sleep
  - Scheduler + Telegram bot run in background threads
"""

import sys
import os
import threading
from http.server import HTTPServer, BaseHTTPRequestHandler


# ── Health Check Server ────────────────────────────────────────────────────────

class HealthHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/health":
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b"OK")
        else:
            self.send_response(404)
            self.end_headers()

    def log_message(self, format, *args):
        pass  # silence default HTTP logs


def start_health_server():
    port = int(os.getenv("PORT", 8000))
    server = HTTPServer(("0.0.0.0", port), HealthHandler)
    print(f"[Health Server] Listening on port {port} at /health")
    server.serve_forever()


# ── Run Modes ──────────────────────────────────────────────────────────────────

def run_production():
    """
    Production mode (Render):
    - Health server on main thread keeps Render happy
    - Scheduler runs in background thread (fires at 8 AM IST)
    - Telegram bot runs in background thread (receives answers)
    """
    from scheduler.scheduler import start_scheduler
    from bot.telegram_bot import run_bot

    # Scheduler thread
    scheduler_thread = threading.Thread(target=start_scheduler, daemon=True)
    scheduler_thread.start()
    print("[Main] Scheduler started in background thread")

    # Telegram bot thread
    bot_thread = threading.Thread(target=run_bot, daemon=True)
    bot_thread.start()
    print("[Main] Telegram bot started in background thread")

    # Health server on main thread (blocks here — keeps process alive)
    start_health_server()


def run_now():
    """Run the full quiz pipeline immediately — for testing."""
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


# ── Entry Point ────────────────────────────────────────────────────────────────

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
        run_production()
