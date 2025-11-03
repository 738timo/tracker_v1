import os
from pathlib import Path

from dotenv import load_dotenv

# Load .env file into process environment (only needs to run once)
load_dotenv()


def _get_bool(name: str, default: bool) -> bool:
    """
    Read an env var like "true"/"false" and return bool.
    Falls back to default if not present.
    """
    raw = os.getenv(name)
    if raw is None:
        return default
    return raw.strip().lower() in ("1", "true", "yes", "on")


# --- Public config values your app can import ---

FLASK_ENV = os.getenv("FLASK_ENV", "development")
DASH_DEBUG = _get_bool("DASH_DEBUG", True)

HOST = os.getenv("HOST", "127.0.0.1")
PORT = int(os.getenv("PORT", "8050"))

DEFAULT_CURRENCY = os.getenv("DEFAULT_CURRENCY", "CHF")

DATA_DIR = Path(os.getenv("DATA_DIR", "data"))
DATA_DIR.mkdir(parents=True, exist_ok=True)
DATABASE_URL = os.getenv("DATABASE_URL", f"sqlite:///{(DATA_DIR / 'app.db').as_posix()}")
