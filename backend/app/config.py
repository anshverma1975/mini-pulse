import os
import re
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

CLIENT_ID = os.getenv("JIRA_CLIENT_ID", "")
CLIENT_SECRET = os.getenv("JIRA_CLIENT_SECRET", "")
REDIRECT_URI = os.getenv("JIRA_REDIRECT_URI", "http://localhost:8000/api/auth/callback")
PROJECT = os.getenv("JIRA_PROJECT", "SE")
if not re.fullmatch(r"[A-Z][A-Z0-9_]+", PROJECT):  # used inside the Jira query, so check it
    raise ValueError("JIRA_PROJECT must be a project key such as SE")
RATE = os.getenv("HOURLY_RATE", "500")
DATABASE_URL = os.getenv("DATABASE_URL") or f"sqlite:///{Path(__file__).resolve().parents[1] / 'pulse.db'}"
# neon gives postgresql://, but sqlalchemy needs to know we use psycopg 3
DATABASE_URL = DATABASE_URL.replace("postgresql://", "postgresql+psycopg://", 1)
REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")
DEMO = not CLIENT_ID
