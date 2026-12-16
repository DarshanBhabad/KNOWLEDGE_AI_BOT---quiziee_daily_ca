# 🎯 AFCAT Daily Quiz Agent

An agentic AI system that delivers a personalized daily current affairs quiz every morning at 8 AM via Telegram — built specifically for AFCAT (Air Force Common Admission Test) preparation.

It fetches real news, generates AFCAT-style MCQ questions using your own Previous Year Questions (PYQs) as style reference, tracks your answers, and sends a performance report every 3 days.

---

## ✨ Features

- 📰 **Daily news fetching** across 11 AFCAT categories
- 🧠 **RAG-powered question generation** — learns your question style from PYQ PDFs
- 📲 **Telegram delivery** with inline A/B/C/D answer buttons
- 📊 **Score tracking** per category in Supabase
- 📈 **3-day performance reports** with trend analysis and weak area advice
- ☁️ **Deployed on Render** (free tier) with UptimeRobot keep-alive

---

## 📂 Project Structure

```
afcat-quiz-agent/
│
├── main.py                      # Entry point — 4 run modes
├── config.py                    # API keys + 11 category definitions
├── requirements.txt
├── render.yaml                  # Render deployment config
│
├── ingestion/
│   ├── pyq_loader.py            # PDF → parsed MCQ questions
│   └── embedder.py              # Questions → ChromaDB vectors
│
├── agents/
│   ├── news_fetcher.py          # NewsAPI → articles by category
│   ├── quiz_generator.py        # RAG + Groq → AFCAT-style MCQs
│   ├── scorer.py                # Evaluate answers → Supabase
│   └── analytics.py            # 3-day performance report
│
├── graph/
│   └── quiz_graph.py            # LangGraph — full pipeline definition
│
├── bot/
│   └── telegram_bot.py          # Send quiz, receive answers
│
├── db/
│   ├── schema.sql               # Supabase table definitions
│   └── supabase_client.py       # All DB read/write functions
│
├── scheduler/
│   └── scheduler.py             # APScheduler — 8 AM IST daily
│
├── data/pyqs/                   # Drop your PYQ PDFs here
└── vector_store/                # ChromaDB lives here (auto-created)
```

---

## 🏗️ Architecture

### High-Level Flow

```
                        ┌─────────────────────┐
                        │   APScheduler        │
                        │   8:00 AM IST daily  │
                        └──────────┬──────────┘
                                   │ triggers
                        ┌──────────▼──────────┐
                        │   LangGraph Graph    │
                        │   (Orchestrator)     │
                        └──────────┬──────────┘
                                   │
              ┌────────────────────┼────────────────────┐
              │                    │                    │
   ┌──────────▼──────┐  ┌─────────▼────────┐  ┌───────▼────────┐
   │  News Fetcher   │  │  RAG Retrieval   │  │  Quiz Generator │
   │                 │  │                  │  │                 │
   │  NewsAPI.org    │  │  ChromaDB        │  │  Groq LLM       │
   │  11 categories  │  │  PYQ vectors     │  │  llama3-70b     │
   └──────────┬──────┘  └─────────┬────────┘  └───────┬────────┘
              └────────────────────┴────────────────────┘
                                   │
                        ┌──────────▼──────────┐
                        │   Telegram Bot       │
                        │   Send questions     │
                        │   Inline A/B/C/D     │
                        └──────────┬──────────┘
                                   │ user taps answer
                        ┌──────────▼──────────┐
                        │   Scorer             │
                        │   Supabase DB        │
                        └──────────┬──────────┘
                                   │ every 3 days
                        ┌──────────▼──────────┐
                        │   Analytics Agent    │
                        │   Groq LLM report    │
                        │   → Telegram         │
                        └─────────────────────┘
```

---

## 🧠 RAG Architecture

RAG (Retrieval-Augmented Generation) is how the system learns your question style from PYQ PDFs instead of generating generic questions.

### How It Works

```
ONE-TIME SETUP
──────────────
Your PYQ PDFs
      │
      ▼
PyMuPDF extracts text
      │
      ▼
Parse individual questions
(question + options + answer)
      │
      ▼
Embed with sentence-transformers
(all-MiniLM-L6-v2, runs locally, free)
      │
      ▼
Store in ChromaDB (vector_store/)
      │
      └──→ Ready for similarity search


EVERY MORNING AT RUNTIME
─────────────────────────
Today's news headline
"India tests BrahMos missile from INS Chennai"
      │
      ▼
Semantic search in ChromaDB
"find me the 3 most similar PYQs"
      │
      ▼
Returns similar PYQs as examples:
  Example 1: "From which base was the Agni-V missile tested?"
  Example 2: "Which ship successfully fired the BrahMos missile?"
  Example 3: "DRDO developed which missile for the Indian Air Force?"
      │
      ▼
LLM Prompt = headline + summary + 3 PYQ examples
      │
      ▼
Groq (llama3-70b) generates question in YOUR style:
  "From which naval vessel was the BrahMos supersonic
   cruise missile recently test-fired?"
  A) INS Vikrant   B) INS Chennai
  C) INS Kolkata   D) INS Visakhapatnam
  Answer: B
```

### Why This Matters

Without RAG, the LLM generates generic quiz questions that may not match AFCAT difficulty or style. With RAG, every generated question resembles the actual PYQs you uploaded — same phrasing patterns, same difficulty level, same focus areas.

---

## 🕸️ LangGraph — How It's Used

LangGraph models the entire pipeline as a **stateful graph**. Each step is a node, edges define what runs next, and a shared state object carries all data through the pipeline.

### The State Object

Every node reads from and writes back to this single state:

```python
class QuizState(TypedDict):
    session_id:   str         # Supabase session ID for today
    date:         str         # today's date
    raw_news:     dict        # { category: [articles] } from NewsAPI
    questions:    list[dict]  # generated MCQs with IDs from Supabase
    user_answers: dict        # { question_id: "A"/"B"/"C"/"D" }
    score:        dict        # { total, correct, score_percent, by_category }
    report:       dict|None   # 3-day report (only on report days)
    error:        str|None    # error message if any node fails
```

### The Graph

```python
graph = StateGraph(QuizState)

# Register nodes
graph.add_node("fetch_news",      fetch_news_node)
graph.add_node("generate_quiz",   generate_quiz_node)
graph.add_node("deliver_quiz",    deliver_quiz_node)
graph.add_node("collect_answers", collect_answers_node)
graph.add_node("score",           score_node)
graph.add_node("analytics",       analytics_node)

# Linear flow
graph.set_entry_point("fetch_news")
graph.add_edge("fetch_news",      "generate_quiz")
graph.add_edge("generate_quiz",   "deliver_quiz")
graph.add_edge("deliver_quiz",    "collect_answers")
graph.add_edge("collect_answers", "score")

# Conditional edge — only run analytics every 3rd day
graph.add_conditional_edges(
    "score",
    should_run_analytics,     # returns "analytics" or "end"
    {
        "analytics": "analytics",
        "end":       END
    }
)
```

### What Each Node Does

| Node | Reads from State | Writes to State |
|---|---|---|
| `fetch_news_node` | — | `session_id`, `date`, `raw_news` |
| `generate_quiz_node` | `raw_news` | `questions` |
| `deliver_quiz_node` | `questions` | — |
| `collect_answers_node` | `session_id` | `user_answers` |
| `score_node` | `questions`, `user_answers` | `score` |
| `analytics_node` | — (reads Supabase directly) | `report` |

### The Conditional Edge

```python
def should_run_analytics(state: QuizState) -> str:
    if should_generate_report():   # True every 3rd day
        return "analytics"
    return "end"
```

This one function controls whether the report runs. No if/else scattered across files — the graph handles the routing.

---

## 📋 News Categories

| # | Category | Questions/Day | Priority |
|---|---|---|---|
| 1 | Defence & Military | 10 | 🔴 High |
| 2 | National & International Affairs | 8 | 🔴 High |
| 3 | Appointments & Resignations | 6 | 🟡 Medium |
| 4 | Awards & Honours | 5 | 🟡 Medium |
| 5 | Science & Technology | 8 | 🟡 Medium |
| 6 | Summits, Events & Conferences | 6 | 🟡 Medium |
| 7 | Government Schemes & Policy | 8 | 🟡 Medium |
| 8 | Banking, Economy & Finance | 10 | 🟡 Medium |
| 9 | Sports | 8 | 🟡 Medium |
| 10 | Obituary | 3 | 🟢 Low |
| 11 | Important Days | 4 | 🟢 Low |

---

## 🗄️ Database Schema (Supabase)

```
quiz_sessions          daily_scores
─────────────          ────────────
id (UUID)              id (UUID)
date                   session_id → quiz_sessions
created_at             date
                       total_questions
questions              correct_answers
─────────              score_percent
id (UUID)              category_scores (JSONB)
session_id             created_at
category
question_text          reports
option_a/b/c/d         ───────
correct_answer         id (UUID)
news_headline          report_date
                       from_date / to_date
user_answers           overall_score
────────────           best_category
id (UUID)              worst_category
session_id             trend
question_id            report_text
user_answer            created_at
is_correct
answered_at
```

---

## 🚀 Setup & Usage

### 1. Clone & Install

```bash
git clone https://github.com/DarshanBhabad/KNOWLEDGE_AI_BOT---quiziee_daily_ca.git
cd KNOWLEDGE_AI_BOT---quiziee_daily_ca
pip install -r requirements.txt
```

### 2. Configure Environment

```bash
cp .env.example .env
# Fill in your keys in .env
```

Required keys:
```
GROQ_API_KEY         # console.groq.com
NEWS_API_KEY         # newsapi.org
SUPABASE_URL         # your Supabase project URL
SUPABASE_KEY         # your Supabase anon key
TELEGRAM_BOT_TOKEN   # from @BotFather on Telegram
TELEGRAM_CHAT_ID     # from @userinfobot on Telegram
```

### 3. Set Up Supabase

Run `db/schema.sql` in your Supabase SQL editor (Project → SQL Editor → paste → Run).

### 4. Ingest Your PYQs

```bash
# Drop your PYQ PDFs into data/pyqs/
python main.py --ingest
```

### 5. Test the Pipeline

```bash
# Run the full quiz pipeline right now (don't wait for 8 AM)
python main.py --now
```

### 6. Run in Production

```bash
python main.py
# Starts scheduler + Telegram bot + health server
```

---

## ☁️ Deployment (Render)

### Why Web Service + Health Check

Render's free tier spins down after 15 minutes of inactivity. Since this app has no real web traffic, a tiny HTTP server runs at `/health` to satisfy Render's health check and keep the service alive.

```
Render Free Web Service
        │
        ├── Main thread  → HTTP server on /health
        ├── Thread 2     → APScheduler (8 AM IST daily)
        └── Thread 3     → Telegram bot (24/7 polling)
```

### Deploy Steps

1. Push to GitHub (CI runs automatically via GitHub Actions)
2. Go to render.com → **New → Web Service**
3. Connect your GitHub repo
4. Render detects `render.yaml` automatically
5. Add env variables in Render dashboard
6. Deploy

### Keep-Alive with UptimeRobot

1. Sign up at uptimerobot.com (free)
2. New Monitor → HTTP(s)
3. URL: `https://your-app.onrender.com/health`
4. Interval: 5 minutes

This prevents Render from sleeping so the 8 AM scheduler never misses.

---

## 🔄 CI/CD (GitHub Actions)

Every push to `main`:

1. **Test job** — installs deps, lints with flake8, runs smoke tests
2. **Deploy job** — if tests pass, triggers Render deploy via webhook

Secrets needed in GitHub (`Settings → Secrets → Actions`):

```
GROQ_API_KEY
NEWS_API_KEY
SUPABASE_URL
SUPABASE_KEY
TELEGRAM_BOT_TOKEN
TELEGRAM_CHAT_ID
RENDER_DEPLOY_HOOK_URL    ← from Render dashboard → Settings → Deploy Hook
```

---

## 📲 Telegram Bot Commands

| Command | Action |
|---|---|
| `/start` | Confirm bot is active |
| `/score` | See today's score |

Answers are submitted via inline buttons (A / B / C / D) on each question message.

---

## 🛠️ Tech Stack

| Layer | Tool |
|---|---|
| Graph orchestration | LangGraph |
| LLM | Groq — llama3-70b-8192 |
| Embeddings | sentence-transformers (all-MiniLM-L6-v2) |
| Vector DB | ChromaDB (local) |
| News | NewsAPI.org |
| Delivery | python-telegram-bot |
| Database | Supabase (Postgres) |
| Scheduler | APScheduler |
| PDF parsing | PyMuPDF |
| Hosting | Render (free tier) |
| Keep-alive | UptimeRobot (free) |
| CI/CD | GitHub Actions |
