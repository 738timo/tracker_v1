# src/modules/formatters.py
from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import Any

from src.modules.models import Holding, Transaction


def format_decimal(value: Decimal | None, decimals: int = 2) -> str:
    """Format Decimal as string with fixed decimals"""
    if value is None:
        return "-"
    return f"{value:,.{decimals}f}"


def format_currency(value: Decimal | None, currency: str = "USD", decimals: int = 2) -> str:
    """Format Decimal as currency string"""
    if value is None:
        return "-"

    symbols = {"USD": "$", "EUR": "€", "CHF": "CHF", "GBP": "£"}
    symbol = symbols.get(currency, currency)

    formatted = format_decimal(value, decimals)
    if currency in ["USD", "GBP"]:
        return f"{symbol}{formatted}"
    else:
        return f"{formatted} {symbol}"


def format_percentage(value: Decimal | None, decimals: int = 2) -> str:
    """Format Decimal as percentage"""
    if value is None:
        return "-"
    return f"{value:,.{decimals}f}%"


def format_date(dt: datetime | None, include_time: bool = False) -> str:
    """Format datetime for display"""
    if dt is None:
        return "-"

    if include_time:
        return dt.strftime("%Y-%m-%d %H:%M")
    return dt.strftime("%Y-%m-%d")


def transaction_to_table_row(txn: Transaction) -> dict[str, Any]:
    """Convert Transaction to dict for DataTable display"""
    return {
        "date": format_date(txn.date, include_time=True),
        "type": txn.transaction_type.value,
        "symbol": txn.symbol or "-",
        "name": txn.name or "-",
        "quantity": format_decimal(txn.quantity, 4),
        "unit_price": format_currency(txn.unit_price, txn.currency),
        "costs": format_currency(txn.costs, txn.currency),
        "net_amount": format_currency(txn.net_amount, txn.currency),
        "currency": txn.currency,
    }


def holding_to_table_row(holding: Holding) -> dict[str, Any]:
    """Convert Holding to dict for DataTable display"""
    return {
        "symbol": holding.symbol,
        "name": holding.name or "-",
        "quantity": format_decimal(holding.quantity, 4),
        "avg_cost": format_currency(holding.avg_cost_per_share, holding.currency),
        "total_cost": format_currency(holding.total_cost_basis, holding.currency),
        "market_value": format_currency(holding.market_value, holding.currency),
        "unrealized_pl": format_currency(holding.unrealized_pl, holding.currency),
        "unrealized_pl_pct": format_percentage(holding.unrealized_pl_pct),
        "dividends": format_currency(holding.total_dividends_received, holding.currency),
        "currency": holding.currency,
    }


def transactions_to_table_data(transactions: list[Transaction]) -> list[dict]:
    """Convert list of Transactions to table data"""
    return [transaction_to_table_row(txn) for txn in transactions]


def holdings_to_table_data(holdings: list[Holding]) -> list[dict]:
    """Convert list of Holdings to table data"""
    return [holding_to_table_row(h) for h in holdings]
