# ─────────────────────────────────────────────
#  Configuration — reads from .env file
# ─────────────────────────────────────────────
import os
from dotenv import load_dotenv
load_dotenv()

# Groq
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
GROQ_MODEL   = "llama3-70b-8192"

# News API
NEWS_API_KEY = os.getenv("NEWS_API_KEY", "")

# Supabase
SUPABASE_URL = os.getenv("SUPABASE_URL", "")
SUPABASE_KEY = os.getenv("SUPABASE_KEY", "")

# Telegram
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "")
TELEGRAM_CHAT_ID   = os.getenv("TELEGRAM_CHAT_ID", "")

# ChromaDB (local vector store)
CHROMA_DB_PATH = "./vector_store"

# Scheduler
QUIZ_HOUR   = 8    # 8 AM
QUIZ_MINUTE = 0

# Report every N days
REPORT_EVERY_N_DAYS = 3

# ─────────────────────────────────────────────
#  News Categories mapped to NewsAPI topics
# ─────────────────────────────────────────────
CATEGORIES = {
    "DEFENCE_MILITARY": {
        "label": "Defence & Military",
        "priority": "HIGH",
        "keywords": ["defence", "military", "army", "navy", "airforce", "DRDO", "weapon", "missile", "IAF", "Indian Army"],
        "num_questions": 10
    },
    "NATIONAL_INTERNATIONAL": {
        "label": "National & International Affairs",
        "priority": "HIGH",
        "keywords": ["India", "government", "international", "bilateral", "treaty", "diplomacy", "UN", "G20"],
        "num_questions": 8
    },
    "APPOINTMENTS_RESIGNATIONS": {
        "label": "Appointments & Resignations",
        "priority": "MEDIUM",
        "keywords": ["appointed", "resigned", "elected", "named", "chief", "director", "chairman", "minister"],
        "num_questions": 6
    },
    "AWARDS_HONOURS": {
        "label": "Awards & Honours",
        "priority": "MEDIUM",
        "keywords": ["award", "honour", "prize", "Nobel", "Padma", "recognition", "medal"],
        "num_questions": 5
    },
    "SCIENCE_TECHNOLOGY": {
        "label": "Science & Technology",
        "priority": "MEDIUM",
        "keywords": ["science", "technology", "ISRO", "space", "AI", "research", "innovation", "satellite"],
        "num_questions": 8
    },
    "SUMMITS_EVENTS": {
        "label": "Summits, Events & Conferences",
        "priority": "MEDIUM",
        "keywords": ["summit", "conference", "meeting", "bilateral", "forum", "event", "G7", "BRICS", "SCO"],
        "num_questions": 6
    },
    "GOVT_SCHEMES_POLICY": {
        "label": "Government Schemes & Policy",
        "priority": "MEDIUM",
        "keywords": ["scheme", "policy", "yojana", "mission", "initiative", "programme", "launch", "government"],
        "num_questions": 8
    },
    "BANKING_ECONOMY": {
        "label": "Banking, Economy & Finance",
        "priority": "MEDIUM",
        "keywords": ["RBI", "economy", "GDP", "bank", "finance", "inflation", "budget", "tax", "rate"],
        "num_questions": 10
    },
    "SPORTS": {
        "label": "Sports",
        "priority": "MEDIUM",
        "keywords": ["cricket", "football", "Olympics", "championship", "tournament", "gold", "medal", "sport"],
        "num_questions": 8
    },
    "OBITUARY": {
        "label": "Obituary",
        "priority": "LOW",
        "keywords": ["died", "passed away", "death", "obituary", "demise"],
        "num_questions": 3
    },
    "IMPORTANT_DAYS": {
        "label": "Important Days",
        "priority": "LOW",
        "keywords": ["national day", "international day", "world day", "anniversary", "foundation day"],
        "num_questions": 4
    },
}
