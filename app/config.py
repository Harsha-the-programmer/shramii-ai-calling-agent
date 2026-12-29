"""Reads settings from .env. Keys are never printed."""
import os
from pathlib import Path

from dotenv import load_dotenv

PROJECT_FOLDER = Path(__file__).parent.parent
load_dotenv(PROJECT_FOLDER / ".env")

# These defaults match docker-compose.yml.
POSTGRES_URL = os.getenv("POSTGRES_URL", "postgresql://repair:localdev@127.0.0.1:5433/repair")
MONGO_URL = os.getenv("MONGO_URL", "mongodb://127.0.0.1:27017")
MONGO_DATABASE = os.getenv("MONGO_DATABASE", "repair")

GROQ_MODEL = os.getenv("GROQ_MODEL", "openai/gpt-oss-20b")
MODEL_FOLDER = PROJECT_FOLDER / "models"
