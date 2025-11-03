# src/modules/schema.py
from __future__ import annotations

from datetime import datetime

from sqlalchemy import (
    Column,
    DateTime,
    ForeignKey,
    Integer,
    MetaData,
    Numeric,
    String,
    Table,
    Text,
)

metadata = MetaData()

portfolios = Table(
    "portfolios",
    metadata,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column("name", String(128), nullable=False),
    Column("created_at", DateTime, nullable=False, default=datetime.utcnow),
)

# Store each CSV row exactly as JSON, linked to a portfolio
raw_transactions = Table(
    "raw_transactions",
    metadata,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column(
        "portfolio_id", Integer, ForeignKey("portfolios.id", ondelete="CASCADE"), nullable=False
    ),
    Column("row_index", Integer, nullable=False),
    Column("data_json", Text, nullable=False),
)

# Market price cache - stores latest prices with timestamp
market_prices = Table(
    "market_prices",
    metadata,
    Column("symbol", String(20), primary_key=True),
    Column("price", Numeric(precision=18, scale=6), nullable=False),
    Column("fetched_at", DateTime, nullable=False, default=datetime.utcnow),
    Column("provider", String(50), nullable=True),  # Which provider gave us this price
    Column("raw_data", Text, nullable=True),  # Store full quote as JSON for debugging
)
