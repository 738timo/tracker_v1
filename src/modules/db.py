# src/modules/db.py
from __future__ import annotations

from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine

from src.config.settings import DATABASE_URL

_engine: Engine | None = None


def get_engine() -> Engine:
    global _engine
    if _engine is None:
        _engine = create_engine(DATABASE_URL, future=True)
        # quick health check
        with _engine.begin() as conn:
            conn.execute(text("SELECT 1"))
    return _engine
