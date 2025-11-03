# src/modules/holdings.py
from __future__ import annotations

from collections import defaultdict
from decimal import Decimal
from typing import Dict

from src.modules.models import Holding, Transaction, TransactionType


def calculate_holdings(transactions: list[Transaction], portfolio_id: int) -> list[Holding]:
    """
    Calculate current holdings from transaction history using FIFO accounting.

    Args:
        transactions: List of Transaction objects, should be sorted by date
        portfolio_id: Portfolio ID

    Returns:
        List of Holding objects for positions with quantity > 0
    """
    # Group transactions by symbol
    positions: Dict[str, dict] = defaultdict(
        lambda: {
            "quantity": Decimal("0"),
            "cost_basis": Decimal("0"),
            "name": None,
            "isin": None,
            "currency": "USD",
            "first_date": None,
            "last_date": None,
            "dividends": Decimal("0"),
            "fees": Decimal("0"),
        }
    )

    for txn in transactions:
        if not txn.symbol:
            # Skip non-asset transactions (fees, payments, etc.)
            continue

        pos = positions[txn.symbol]

        # Update metadata
        if pos["name"] is None:
            pos["name"] = txn.name
        if pos["isin"] is None:
            pos["isin"] = txn.isin
        pos["currency"] = txn.currency

        if pos["first_date"] is None or txn.date < pos["first_date"]:
            pos["first_date"] = txn.date
        if pos["last_date"] is None or txn.date > pos["last_date"]:
            pos["last_date"] = txn.date

        # Process transaction based on type
        if txn.transaction_type == TransactionType.BUY:
            # Add to position: increase quantity and cost basis
            # Cost basis = (price * qty) + fees
            pos["quantity"] += txn.quantity
            pos["cost_basis"] += abs(txn.net_amount)  # net_amount is negative for buys

        elif txn.transaction_type == TransactionType.SELL:
            # Reduce position (FIFO - we just reduce proportionally for simplicity)
            if pos["quantity"] > 0:
                sold_ratio = txn.quantity / pos["quantity"]
                pos["cost_basis"] *= Decimal("1") - sold_ratio
                pos["quantity"] -= txn.quantity

        elif txn.transaction_type == TransactionType.DIVIDEND:
            # Track dividends received
            pos["dividends"] += abs(txn.net_amount)

        elif txn.transaction_type == TransactionType.MERGER:
            # Handle mergers: adjust quantity
            # Negative quantity = stock taken away, positive = received
            pos["quantity"] += txn.quantity
            # Don't adjust cost basis for mergers (stock exchange)

    # Build Holding objects for non-zero positions
    holdings = []
    for symbol, pos in positions.items():
        if pos["quantity"] <= 0:
            continue  # Skip closed positions

        avg_cost = pos["cost_basis"] / pos["quantity"] if pos["quantity"] > 0 else Decimal("0")

        holding = Holding(
            portfolio_id=portfolio_id,
            symbol=symbol,
            name=pos["name"],
            isin=pos["isin"],
            quantity=pos["quantity"],
            avg_cost_per_share=avg_cost,
            total_cost_basis=pos["cost_basis"],
            currency=pos["currency"],
            total_dividends_received=pos["dividends"],
            total_fees_paid=pos["fees"],
            first_purchase_date=pos["first_date"],
            last_transaction_date=pos["last_date"],
        )
        holdings.append(holding)

    return holdings


def enrich_holdings_with_market_data(holdings: list[Holding]) -> list[Holding]:
    """
    Fetch current market prices and calculate P&L for each holding.
    Uses intelligent caching to minimize API calls.

    Args:
        holdings: List of Holding objects without market data

    Returns:
        Same holdings enriched with current_price, market_value, unrealized_pl
    """
    from src.modules.price_cache import get_prices_batch_with_cache

    if not holdings:
        return holdings

    # Get all symbols
    symbols = [h.symbol for h in holdings if h.symbol]

    if not symbols:
        return holdings

    # Fetch all prices at once (with caching)
    prices = get_prices_batch_with_cache(symbols)

    # Apply prices to holdings
    for holding in holdings:
        price = prices.get(holding.symbol.upper())

        if price:
            holding.current_price = price
            holding.market_value = holding.quantity * holding.current_price
            holding.unrealized_pl = holding.market_value - holding.total_cost_basis

            # Calculate percentage
            if holding.total_cost_basis > 0:
                holding.unrealized_pl_pct = (
                    holding.unrealized_pl / holding.total_cost_basis
                ) * Decimal("100")

    return holdings


def calculate_portfolio_summary(holdings: list[Holding]) -> dict:
    """
    Calculate portfolio-level summary statistics.

    Returns:
        Dictionary with total_cost_basis, total_market_value, total_unrealized_pl, etc.
    """
    summary = {
        "total_cost_basis": Decimal("0"),
        "total_market_value": Decimal("0"),
        "total_unrealized_pl": Decimal("0"),
        "total_dividends": Decimal("0"),
        "num_positions": len(holdings),
        "positions_with_profit": 0,
        "positions_with_loss": 0,
    }

    for holding in holdings:
        summary["total_cost_basis"] += holding.total_cost_basis
        summary["total_dividends"] += holding.total_dividends_received

        if holding.market_value:
            summary["total_market_value"] += holding.market_value

        if holding.unrealized_pl:
            summary["total_unrealized_pl"] += holding.unrealized_pl
            if holding.unrealized_pl > 0:
                summary["positions_with_profit"] += 1
            elif holding.unrealized_pl < 0:
                summary["positions_with_loss"] += 1

    return summary
