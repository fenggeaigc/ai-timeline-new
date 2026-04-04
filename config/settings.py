"""
AI Timeline Configuration Settings
"""
import os
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Base paths
BASE_DIR = Path(__file__).parent.parent
DATA_DIR = BASE_DIR / "data"
LOGS_DIR = BASE_DIR / "logs"

# Ensure directories exist
DATA_DIR.mkdir(exist_ok=True)
LOGS_DIR.mkdir(exist_ok=True)

# Database
DATABASE_URL = os.getenv("DATABASE_URL", f"sqlite:///{DATA_DIR}/ai_timeline.db")

# Logging
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
LOG_FILE = os.getenv("LOG_FILE", str(LOGS_DIR / "ai_timeline.log"))

# Fetcher Settings
USER_AGENT = os.getenv(
    "USER_AGENT", 
    "AITimelineBot/1.0 (contact@example.com)"
)
DEFAULT_DELAY_SECONDS = int(os.getenv("DEFAULT_DELAY_SECONDS", "5"))
DEFAULT_TIMEOUT_SECONDS = int(os.getenv("DEFAULT_TIMEOUT_SECONDS", "30"))
DEFAULT_RETRY_TIMES = int(os.getenv("DEFAULT_RETRY_TIMES", "3"))
DEFAULT_RETRY_DELAY = int(os.getenv("DEFAULT_RETRY_DELAY", "60"))

# arXiv API Settings
ARXIV_API_URL = "http://export.arxiv.org/api/query"
ARXIV_MAX_RESULTS = int(os.getenv("ARXIV_MAX_RESULTS", "50"))
ARXIV_DELAY_SECONDS = int(os.getenv("ARXIV_DELAY_SECONDS", "3"))
ARXIV_CATEGORIES = [
    "cs.AI",      # Artificial Intelligence
    "cs.CL",      # Computation and Language
    "cs.CV",      # Computer Vision
    "cs.LG",      # Machine Learning
]

# RSS Feed Sources
RSS_SOURCES = {
    "openai": {
        "name": "OpenAI Blog",
        "url": "https://openai.com/blog/rss.xml",
        "category": "companies"
    },
    "anthropic": {
        "name": "Anthropic Blog", 
        "url": "https://www.anthropic.com/rss.xml",
        "category": "companies"
    },
    "huggingface": {
        "name": "Hugging Face Blog",
        "url": "https://huggingface.co/blog/feed.xml",
        "category": "community"
    },
    "google_ai": {
        "name": "Google AI Blog",
        "url": "https://ai.googleblog.com/feeds/posts/default",
        "category": "companies"
    }
}

# Scheduler Settings
SCHEDULE_TIME = os.getenv("SCHEDULE_TIME", "08:00")

# Content Processing
MIN_QUALITY_SCORE = 70
MAX_EVENTS_PER_DAY = 50