# src/modules/portfolio_store.py
from __future__ import annotations

from sqlalchemy import insert, select

from src.modules.db import get_engine
from src.modules.holdings import calculate_holdings
from src.modules.models import Holding, Portfolio, Transaction
from src.modules.parser import parse_all_transactions
from src.modules.schema import portfolios, raw_transactions


def list_portfolios() -> list[dict]:
    """Get all portfolios for dropdown selector"""
    with get_engine().connect() as c:
        rows = c.execute(select(portfolios.c.id, portfolios.c.name)).all()
    return [{"value": str(r.id), "label": r.name} for r in rows]


def get_portfolio(portfolio_id: int) -> Portfolio | None:
    """Get a single portfolio by ID"""
    with get_engine().connect() as c:
        row = c.execute(
            select(portfolios.c.id, portfolios.c.name, portfolios.c.created_at).where(
                portfolios.c.id == portfolio_id
            )
        ).first()

    if not row:
        return None

    return Portfolio(
        id=row.id,
        name=row.name,
        created_at=row.created_at,
    )


def create_portfolio(name: str) -> dict:
    """Create a new portfolio"""
    nm = name.strip()
    with get_engine().begin() as c:
        res = c.execute(insert(portfolios).values(name=nm))
        pid = res.inserted_primary_key[0]
    return {"id": pid, "name": nm}


def insert_raw_rows(portfolio_id: int, records: list[str]) -> int:
    """Insert raw CSV rows as JSON into raw_transactions table"""
    if not records:
        return 0
    payload = [
        {"portfolio_id": int(portfolio_id), "row_index": i, "data_json": rec}
        for i, rec in enumerate(records)
    ]
    with get_engine().begin() as c:
        c.execute(insert(raw_transactions), payload)
    return len(records)


def get_raw_transactions(portfolio_id: int) -> list[tuple[int, str]]:
    """Retrieve raw CSV rows for a portfolio"""
    with get_engine().connect() as c:
        rows = c.execute(
            select(raw_transactions.c.row_index, raw_transactions.c.data_json)
            .where(raw_transactions.c.portfolio_id == portfolio_id)
            .order_by(raw_transactions.c.row_index)
        ).all()
    return [(r.row_index, r.data_json) for r in rows]


def get_transactions(portfolio_id: int) -> list[Transaction]:
    """
    Get parsed transactions for a portfolio.
    Reads raw JSON rows from DB and parses them into Transaction objects.
    """
    raw_rows = get_raw_transactions(portfolio_id)
    return parse_all_transactions(portfolio_id, raw_rows)


def get_holdings(portfolio_id: int, include_market_data: bool = True) -> list[Holding]:
    """
    Calculate current holdings for a portfolio from transaction history.

    Args:
        portfolio_id: Portfolio ID
        include_market_data: If True, fetch live prices and calculate P&L (default: True)
    """
    from src.modules.holdings import enrich_holdings_with_market_data

    transactions = get_transactions(portfolio_id)
    holdings = calculate_holdings(transactions, portfolio_id)

    # Enrich with live market data
    if include_market_data and holdings:
        holdings = enrich_holdings_with_market_data(holdings)

    return holdings


def get_portfolio_stats(portfolio_id: int) -> dict:
    """
    Get quick stats for a portfolio.

    Returns:
        {
            "total_transactions": int,
            "num_holdings": int,
            "total_cost_basis": Decimal,
            "earliest_transaction": datetime | None,
            "latest_transaction": datetime | None,
        }
    """
    transactions = get_transactions(portfolio_id)
    holdings = calculate_holdings(transactions, portfolio_id)

    from decimal import Decimal

    stats = {
        "total_transactions": len(transactions),
        "num_holdings": len(holdings),
        "total_cost_basis": sum((h.total_cost_basis for h in holdings), Decimal("0")),
        "earliest_transaction": None,
        "latest_transaction": None,
    }

    if transactions:
        stats["earliest_transaction"] = min(t.date for t in transactions)
        stats["latest_transaction"] = max(t.date for t in transactions)

    return stats
