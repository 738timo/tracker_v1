# src/modules/ingest.py
from __future__ import annotations

import base64
import io
import json

import pandas as pd

from src.modules.portfolio_store import insert_raw_rows


def _decode(contents: str) -> str:
    """Decode base64 file contents"""
    _, b64 = contents.split(",", 1)
    return base64.b64decode(b64).decode("utf-8", errors="replace")


def ingest_csv_to_portfolio(contents: str, portfolio_id: int) -> int:
    """
    Import CSV into portfolio.
    Handles Swissquote format with semicolon delimiter.
    """
    text = _decode(contents)

    # CRITICAL: Swissquote uses semicolon delimiter!
    df = pd.read_csv(io.StringIO(text), sep=";", encoding="utf-8")

    # Strip whitespace from column names
    df.columns = [str(c).strip() for c in df.columns]

    # Convert to JSON records (preserve all data)
    records = [json.dumps(r, ensure_ascii=False) for r in df.to_dict(orient="records")]

    # Store in database
    return insert_raw_rows(int(portfolio_id), records)
