"""
config.py - Central settings for the AI Study Assistant learning platform.

What it is:
    One place that stores all app settings, Gemini config loaded from ".env",
    database location, navigation pages, and gamification badge definitions.
Why we need it:
    We should NEVER hardcode API keys directly inside our Python files.
    Keeping settings in one file also makes the project easy to maintain.
"""

import os
from pathlib import Path
from dotenv import load_dotenv

# Always look for ".env" in the same folder as this config.py file,
# even if you launch Streamlit from a different directory.
BASE_DIR = Path(__file__).resolve().parent
ENV_PATH = BASE_DIR / ".env"
load_dotenv(dotenv_path=ENV_PATH)

# --- App Information ---
APP_TITLE = "AI Study Assistant"
APP_SUBTITLE = "Your interactive AI-powered learning platform"

# How many recent chat messages to send to the LLM for follow-up context.
MAX_HISTORY_MESSAGES = 8

# --- Persistent Database Configuration ---
# Local default: study_assistant.db inside the project folder.
# On Render with a Persistent Disk mounted at /var/data, set:
#   DB_PATH=/var/data/study_assistant.db
# Or for Render PostgreSQL / external DB, set:
#   DATABASE_URL=postgresql://...
_raw_db_path = os.getenv("DB_PATH", "").strip()
DB_PATH = Path(_raw_db_path) if _raw_db_path else (BASE_DIR / "study_assistant.db")

_raw_db_url = os.getenv("DATABASE_URL", "")
_POSTGRES_URL_PREFIXES = (
    "postgresql+psycopg2://",
    "postgresql+psycopg://",
    "postgresql://",
    "postgres+psycopg2://",
    "postgres+psycopg://",
    "postgres://",
)


def normalize_database_url(raw_url: str, default_db_path: Path = DB_PATH) -> str:
    """
    Normalize a database URL so PostgreSQL always uses the psycopg2 driver,
    while preserving SQLite URLs and falling back to local SQLite when unset.
    """
    url = (raw_url or "").strip()
    if not url:
        return f"sqlite:///{default_db_path.as_posix()}"

    lower_url = url.lower()
    for prefix in _POSTGRES_URL_PREFIXES:
        if lower_url.startswith(prefix):
            return f"postgresql+psycopg2://{url[len(prefix):]}"

    return url


DATABASE_URL = normalize_database_url(_raw_db_url)

# --- Gemini Settings (loaded from environment variables) ---
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "").strip()
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite").strip() or "gemini-3.5-flash-lite"


def _read_temperature(default: float = 0.4) -> float:
    """Safely convert GEMINI_TEMPERATURE from text to a number between 0 and 2."""
    raw_value = os.getenv("GEMINI_TEMPERATURE", str(default)).strip()
    try:
        value = float(raw_value)
        if 0.0 <= value <= 2.0:
            return value
        return default
    except ValueError:
        return default


GEMINI_TEMPERATURE = _read_temperature()

# Placeholder value from ".env.example" so we can warn beginners clearly.
_PLACEHOLDER_KEY = "your_gemini_api_key_here"

# --- Menu Options for Ask AI Tool Routing ---
TOOL_MENU_OPTIONS = {
    "auto": "Auto (Let AI choose)",
    "qa": "Question Answering",
    "notes": "Notes Generator",
    "quiz": "Quiz Generator",
    "planner": "Study Planner",
    "summarizer": "Text Summarizer",
}

# --- Main Sidebar Navigation Pages ---
APP_PAGES = [
    ("dashboard", "🏠 Dashboard"),
    ("ask_ai", "💬 Ask AI"),
    ("notes", "📝 Notes Generator"),
    ("visuals", "🎨 Visual Learning Studio"),
    ("quiz", "❓ Quiz Center"),
    ("planner", "📅 Study Planner"),
    ("analytics", "📊 Progress & Analytics"),
    ("rewards", "🏆 Rewards & Achievements"),
    ("settings", "⚙️ Settings"),
]

# --- Gamification Points Rules ---
POINTS_CONFIG = {
    "task_completed": 20,
    "quiz_completed": 30,
    "quiz_perfect_bonus": 50,
    "notes_generated": 15,
    "question_asked": 5,
    "summary_generated": 10,
    "visual_created": 10,
    "daily_goal_bonus": 40,
    "streak_daily_bonus": 10,
}

# --- Real Badges & Virtual Gifts Catalog ---
BADGE_CATALOG = [
    {
        "code": "first_quiz",
        "title": "First Quiz Completed",
        "icon": "🎯",
        "description": "Completed your very first quiz attempt.",
        "gift": "Starter Trophy",
        "gift_icon": "🥉",
    },
    {
        "code": "first_notes",
        "title": "First Notes Generated",
        "icon": "📘",
        "description": "Generated your very first Smart Notes sheet.",
        "gift": "Golden Pen",
        "gift_icon": "🖊️",
    },
    {
        "code": "streak_3",
        "title": "3-Day Streak",
        "icon": "🔥",
        "description": "Studied for 3 consecutive calendar days.",
        "gift": "Spark Emblem",
        "gift_icon": "✨",
    },
    {
        "code": "streak_7",
        "title": "7-Day Streak",
        "icon": "🚀",
        "description": "Maintained a full 7-day daily learning streak.",
        "gift": "Rocket Companion",
        "gift_icon": "🛰️",
    },
    {
        "code": "streak_30",
        "title": "30-Day Streak",
        "icon": "👑",
        "description": "Incredible! Studied for 30 consecutive days.",
        "gift": "Crown of Consistency",
        "gift_icon": "💎",
    },
    {
        "code": "perfect_score",
        "title": "Perfect Score",
        "icon": "💯",
        "description": "Scored 100% on a completed quiz.",
        "gift": "Diamond Medal",
        "gift_icon": "🥇",
    },
    {
        "code": "study_champion",
        "title": "Study Champion",
        "icon": "🏅",
        "description": "Completed at least 10 study tasks or 500 reward points.",
        "gift": "Champion Cape",
        "gift_icon": "🦸",
    },
    {
        "code": "knowledge_explorer",
        "title": "Knowledge Explorer",
        "icon": "🧭",
        "description": "Generated notes, completed a quiz, and used a visual or Ask AI tool.",
        "gift": "Explorer Compass",
        "gift_icon": "🗺️",
    },
    {
        "code": "daily_goal_achiever",
        "title": "Daily Goal Achiever",
        "icon": "🌟",
        "description": "Reached your daily study minutes goal for the day.",
        "gift": "Star Lantern",
        "gift_icon": "🏮",
    },
]

BADGE_MAP = {badge["code"]: badge for badge in BADGE_CATALOG}

# --- Supported Visual Learning Subjects & 3D Models ---
DEFAULT_TIMEZONES = [
    "Local System",
    "Asia/Kolkata",
    "UTC",
    "America/New_York",
    "America/Los_Angeles",
    "Europe/London",
    "Europe/Berlin",
    "Asia/Tokyo",
    "Australia/Sydney",
]


def validate_config() -> tuple[bool, str]:
    """
    Check whether the Google Gemini API key is ready to use.

    Returns:
        (True, "ok message") if the key is configured.
        (False, "helpful instructions") if it is missing or still a placeholder.
    """
    api_key = os.getenv("GEMINI_API_KEY", GEMINI_API_KEY).strip()

    if not api_key or api_key == _PLACEHOLDER_KEY:
        return (
            False,
            "Gemini API key is missing. Set `GEMINI_API_KEY` in your `.env` file (locally) "
            "or in Render Environment Variables (production), then restart the app.",
        )

    return (True, f"Gemini configuration ready (model: {GEMINI_MODEL}).")
