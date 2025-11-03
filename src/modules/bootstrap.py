# src/modules/bootstrap.py
from __future__ import annotations

from src.modules.db import get_engine
from src.modules.schema import metadata


def ensure_schema() -> None:
    eng = get_engine()
    # create tables if not present
    with eng.begin() as conn:
        metadata.create_all(conn)
