"""
Telegram Bot
────────────
Handles:
- Sending daily quiz questions
- Collecting user answers (inline buttons A/B/C/D)
- Sending 3-day performance reports
"""

import asyncio
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application, CallbackQueryHandler, CommandHandler, ContextTypes
)
from db.supabase_client import save_answer, supabase
from config import TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID, CATEGORIES


# ── Formatting Helpers ─────────────────────────────────────────────────────────

def format_question(q: dict, index: int, total: int) -> str:
    category_label = CATEGORIES.get(q["category"], {}).get("label", q["category"])
    return (
        f"📰 *{category_label}*\n"
        f"━━━━━━━━━━━━━━━━━━━━━━\n"
        f"*Q{index}/{total}:* {q['question_text']}\n\n"
        f"🅐 {q['option_a']}\n"
        f"🅑 {q['option_b']}\n"
        f"🅒 {q['option_c']}\n"
        f"🅓 {q['option_d']}\n\n"
        f"_Source: {q.get('news_headline', ''[:60])}_"
    )


def answer_keyboard(question_id: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([[
        InlineKeyboardButton("A", callback_data=f"{question_id}|A"),
        InlineKeyboardButton("B", callback_data=f"{question_id}|B"),
        InlineKeyboardButton("C", callback_data=f"{question_id}|C"),
        InlineKeyboardButton("D", callback_data=f"{question_id}|D"),
    ]])


def format_report(report: dict) -> str:
    trend_emoji = {"improving": "📈", "declining": "📉", "stable": "➡️"}.get(report["trend"], "")
    best_label  = CATEGORIES.get(report["best_category"],  {}).get("label", report["best_category"])
    worst_label = CATEGORIES.get(report["worst_category"], {}).get("label", report["worst_category"])

    return (
        f"📊 *3-Day Performance Report*\n"
        f"━━━━━━━━━━━━━━━━━━━━━━\n"
        f"📅 Period: {report['from_date']} → {report['to_date']}\n"
        f"🎯 Overall Score: *{report['overall_score']}%*\n"
        f"{trend_emoji} Trend: *{report['trend'].capitalize()}*\n\n"
        f"✅ Best Category: *{best_label}*\n"
        f"⚠️ Needs Work: *{worst_label}*\n\n"
        f"{report['report_text']}"
    )


# ── Send Functions (called from LangGraph nodes) ───────────────────────────────

def send_quiz(questions: list[dict], quiz_date: str):
    """Send all quiz questions to Telegram. Blocking call."""
    asyncio.run(_send_quiz_async(questions, quiz_date))


def send_report(report: dict):
    """Send 3-day report to Telegram. Blocking call."""
    asyncio.run(_send_report_async(report))


async def _send_quiz_async(questions: list[dict], quiz_date: str):
    bot = Application.builder().token(TELEGRAM_BOT_TOKEN).build()
    async with bot:
        # Header message
        await bot.bot.send_message(
            chat_id=TELEGRAM_CHAT_ID,
            text=(
                f"🌅 *Good Morning! AFCAT Daily Quiz*\n"
                f"📅 {quiz_date}\n\n"
                f"You have *{len(questions)} questions* today.\n"
                f"Tap A, B, C or D to answer each one. Good luck! 🎯"
            ),
            parse_mode="Markdown"
        )

        # Send each question
        for i, q in enumerate(questions, 1):
            text = format_question(q, i, len(questions))
            await bot.bot.send_message(
                chat_id=TELEGRAM_CHAT_ID,
                text=text,
                parse_mode="Markdown",
                reply_markup=answer_keyboard(q["id"])
            )


async def _send_report_async(report: dict):
    bot = Application.builder().token(TELEGRAM_BOT_TOKEN).build()
    async with bot:
        await bot.bot.send_message(
            chat_id=TELEGRAM_CHAT_ID,
            text=format_report(report),
            parse_mode="Markdown"
        )


# ── Answer Handler (runs continuously) ────────────────────────────────────────

async def handle_answer(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Called when user taps A/B/C/D on a question."""
    query = update.callback_query
    await query.answer()

    # Parse callback data: "question_id|answer"
    parts       = query.data.split("|")
    question_id = parts[0]
    user_answer = parts[1]

    # Look up correct answer and session from DB
    res = supabase.table("questions").select("*").eq("id", question_id).execute()
    if not res.data:
        await query.edit_message_reply_markup(reply_markup=None)
        return

    question       = res.data[0]
    correct_answer = question["correct_answer"].upper()
    is_correct     = (user_answer == correct_answer)
    session_id     = question["session_id"]

    # Save to DB
    save_answer(session_id, question_id, user_answer, is_correct)

    # Update message to show result
    result_text = "✅ Correct!" if is_correct else f"❌ Wrong! Correct: *{correct_answer}*"
    await query.edit_message_text(
        text=f"{query.message.text}\n\n{result_text}",
        parse_mode="Markdown",
        reply_markup=None   # remove buttons after answering
    )


async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "👋 AFCAT Quiz Bot is active!\n"
        "You'll receive your daily quiz at 8:00 AM.\n"
        "Use /score to see today's score."
    )


async def score_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Show today's score on demand."""
    from datetime import date
    today = date.today().isoformat()
    res = (supabase.table("daily_scores")
           .select("*")
           .eq("date", today)
           .execute())

    if res.data:
        s = res.data[0]
        await update.message.reply_text(
            f"📊 Today's Score ({today})\n"
            f"✅ {s['correct_answers']}/{s['total_questions']} = {s['score_percent']}%",
            parse_mode="Markdown"
        )
    else:
        await update.message.reply_text("No score recorded for today yet.")


def run_bot():
    """Start the bot in polling mode (for receiving answers)."""
    app = Application.builder().token(TELEGRAM_BOT_TOKEN).build()
    app.add_handler(CommandHandler("start", start_command))
    app.add_handler(CommandHandler("score", score_command))
    app.add_handler(CallbackQueryHandler(handle_answer))
    print("[Telegram Bot] Starting polling...")
    app.run_polling()


if __name__ == "__main__":
    run_bot()
