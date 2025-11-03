"""
Transaction Parser - Production Version
========================================

Parses raw CSV rows (stored as JSON) into Transaction objects.
Handles multiple broker formats with smart exchange and symbol resolution.

Features:
- Multi-broker CSV support
- ISIN to ticker conversion
- Exchange resolution from currency
- Comprehensive error handling
- Detailed logging

Supported Brokers:
- Swissquote
- Interactive Brokers (with minimal changes)
- Generic CSV formats

Author: Portfolio Tracker Team
License: MIT
"""

from __future__ import annotations

import json
import logging
from datetime import datetime
from decimal import Decimal, InvalidOperation
from typing import Any, Optional

import pandas as pd

from src.data.exchange_resolver import ExchangeResolver
from src.data.isin_resolver import is_isin, normalize_symbol
from src.modules.models import Transaction, TransactionType

logger = logging.getLogger(__name__)


def _safe_decimal(value: Any, default: Decimal = Decimal("0")) -> Decimal:
    """
    Safely convert value to Decimal, handling empty/invalid values.

    Args:
        value: Value to convert
        default: Default value if conversion fails

    Returns:
        Decimal value or default
    """
    if value is None or value == "" or value == "-":
        return default

    try:
        # Remove formatting
        clean = str(value).strip().replace(",", "").replace(" ", "")
        return Decimal(clean)
    except (InvalidOperation, ValueError, TypeError):
        logger.debug(f"Could not convert '{value}' to Decimal, using default")
        return default


def _parse_date(date_str: str) -> datetime:
    """
    Parse date string in multiple formats.

    Supports:
    - DD-MM-YYYY HH:MM:SS (Swissquote)
    - DD-MM-YYYY
    - YYYY-MM-DD HH:MM:SS
    - YYYY-MM-DD
    - DD/MM/YYYY

    Args:
        date_str: Date string from CSV

    Returns:
        Parsed datetime

    Raises:
        ValueError: If date cannot be parsed
    """
    if not date_str or not date_str.strip():
        raise ValueError("Empty date string")

    date_str = date_str.strip()

    # Try common formats
    formats = [
        "%d-%m-%Y %H:%M:%S",  # Swissquote format
        "%d-%m-%Y",
        "%Y-%m-%d %H:%M:%S",
        "%Y-%m-%d",
        "%d/%m/%Y",
        "%m/%d/%Y",
        "%Y/%m/%d",
    ]

    for fmt in formats:
        try:
            return datetime.strptime(date_str, fmt)
        except ValueError:
            continue

    raise ValueError(f"Cannot parse date: {date_str}")


def _resolve_symbol_and_exchange(
    raw_symbol: Optional[str],
    isin: Optional[str],
    transaction_currency: Optional[str],
    explicit_exchange: Optional[str] = None,
) -> tuple[Optional[str], Optional[str]]:
    """
    Resolve symbol and exchange from transaction data.

    Resolution Logic:
    1. Determine base ticker (from Symbol or ISIN)
    2. Resolve exchange (from currency, ISIN, or OpenFIGI)
    3. Build qualified ticker (ticker.exchange)

    Args:
        raw_symbol: Symbol from CSV (may be ticker or ISIN)
        isin: ISIN from CSV
        transaction_currency: Currency of transaction
        explicit_exchange: Exchange from CSV if available

    Returns:
        Tuple of (qualified_ticker, exchange_code)
        Example: ("GOOG.US", "US")
    """
    # Clean inputs
    if raw_symbol:
        raw_symbol = str(raw_symbol).strip().upper()
    if isin:
        isin = str(isin).strip().upper()

    # For non-security transactions (fees, cash, etc), no symbol needed
    if not isin:
        return (raw_symbol, None)

    # Step 1: Determine base ticker
    ticker = None

    # Case 1: Symbol field has a ticker (not ISIN)
    if raw_symbol and not is_isin(raw_symbol):
        ticker = raw_symbol
        logger.debug(f"Using ticker from Symbol field: {ticker}")

    # Case 2: Symbol field IS an ISIN
    elif raw_symbol and is_isin(raw_symbol):
        logger.info(f"Symbol field contains ISIN: {raw_symbol}")
        resolved = normalize_symbol(raw_symbol, include_exchange=False)
        if resolved != raw_symbol:
            ticker = resolved
            logger.debug(f"Resolved ticker from Symbol ISIN: {ticker}")

    # Case 3: No symbol, resolve from ISIN field
    if not ticker and isin and is_isin(isin):
        resolved = normalize_symbol(isin, include_exchange=False)
        if resolved != isin:
            ticker = resolved
            logger.debug(f"Resolved ticker from ISIN field: {ticker}")

    # If we still don't have a ticker, can't proceed
    if not ticker:
        logger.warning(f"Could not resolve ticker for ISIN: {isin}")
        return (None, None)

    # Step 2: Resolve exchange
    resolver = ExchangeResolver()
    resolution = resolver.resolve(
        isin=isin,
        ticker=ticker,
        transaction_currency=transaction_currency,
        explicit_exchange=explicit_exchange,
    )

    logger.info(
        f"📍 Resolved {isin} → {resolution.qualified_ticker} "
        f"(confidence: {resolution.confidence.value}, source: {resolution.source.value})"
    )

    return (resolution.qualified_ticker, resolution.exchange_code)


def parse_transaction_from_json(
    portfolio_id: int,
    row_index: int,
    data_json: str,
) -> Transaction:
    """
    Parse a raw CSV row (stored as JSON) into a Transaction object.

    Expected CSV Columns (Swissquote format):
    - Date (required)
    - Transaction (required)
    - Symbol (optional)
    - ISIN (optional)
    - Quantity
    - Unit price
    - Costs
    - Net Amount
    - Net Amount currency (important for exchange resolution!)
    - Currency
    - Order #
    - Name
    - Accrued Interest
    - Balance

    Args:
        portfolio_id: Portfolio ID
        row_index: Row index in original CSV
        data_json: JSON string of row data

    Returns:
        Transaction object

    Raises:
        ValueError: If required fields are missing
    """
    try:
        row = json.loads(data_json)
    except json.JSONDecodeError as e:
        logger.error(f"Failed to parse JSON for row {row_index}: {e}")
        raise ValueError(f"Invalid JSON: {e}")

    errors = []

    # Debug logging for first row
    if row_index == 0:
        logger.debug(f"CSV columns: {list(row.keys())}")
        logger.debug(f"First row data: {row}")

    # --- Parse Date (Required) ---
    try:
        date_str = row.get("Date", "")
        if date_str and not pd.isna(date_str):
            date = _parse_date(str(date_str))
        else:
            raise ValueError("Missing date")
    except Exception as e:
        date = datetime.now()
        errors.append(f"Invalid date: {e}")
        logger.warning(f"Row {row_index}: Date parsing failed, using current time")

    # --- Parse Transaction Type (Required) ---
    transaction_type = TransactionType.from_csv_value(row.get("Transaction", ""))
    if transaction_type == TransactionType.UNKNOWN:
        errors.append(f"Unknown transaction type: {row.get('Transaction')}")
        logger.warning(f"Row {row_index}: Unknown transaction type")

    # --- Extract Raw Data ---
    raw_symbol = row.get("Symbol")
    if raw_symbol and not pd.isna(raw_symbol):
        raw_symbol = str(raw_symbol).strip()
    else:
        raw_symbol = None

    raw_isin = row.get("ISIN")
    if raw_isin and not pd.isna(raw_isin):
        raw_isin = str(raw_isin).strip()
    else:
        raw_isin = None

    # Transaction currency - KEY for exchange resolution!
    transaction_currency = row.get("Net Amount currency")
    if transaction_currency and not pd.isna(transaction_currency):
        transaction_currency = str(transaction_currency).strip()
    else:
        transaction_currency = None

    # --- Resolve Symbol and Exchange ---
    qualified_symbol, exchange_code = _resolve_symbol_and_exchange(
        raw_symbol=raw_symbol,
        isin=raw_isin,
        transaction_currency=transaction_currency,
        explicit_exchange=None,  # Swissquote CSV doesn't have this
    )

    # --- Parse Name ---
    name = row.get("Name")
    if name and not pd.isna(name):
        name = str(name).strip()
    else:
        name = None

    # --- Parse Numeric Fields ---
    quantity = _safe_decimal(row.get("Quantity"))
    unit_price = _safe_decimal(row.get("Unit price"))
    costs = _safe_decimal(row.get("Costs"))
    accrued_interest = _safe_decimal(row.get("Accrued Interest"))
    net_amount = _safe_decimal(row.get("Net Amount"))

    # --- Parse Currency ---
    currency = transaction_currency or row.get("Currency") or "USD"
    if currency and not pd.isna(currency):
        currency = str(currency).strip()
    else:
        currency = "USD"

    # --- Parse Optional Fields ---
    order_number = row.get("Order #")
    if order_number:
        order_str = str(order_number).strip()
        # Filter out placeholder values
        if order_str and order_str not in ("0", "00000000", ""):
            order_number = order_str
        else:
            order_number = None
    else:
        order_number = None

    net_amount_account = _safe_decimal(row.get("Net Amount in account currency"), None)

    balance = _safe_decimal(row.get("Balance"), None)

    balance_currency = row.get("Currency")
    if balance_currency and not pd.isna(balance_currency):
        balance_currency = str(balance_currency).strip()
    else:
        balance_currency = None

    # --- Create Transaction Object ---
    return Transaction(
        portfolio_id=portfolio_id,
        row_index=row_index,
        date=date,
        transaction_type=transaction_type,
        symbol=qualified_symbol,  # ✅ Exchange-qualified (e.g., "GOOG.US")
        name=name,
        isin=raw_isin,  # ✅ Original ISIN preserved
        quantity=quantity,
        unit_price=unit_price,
        costs=costs,
        accrued_interest=accrued_interest,
        net_amount=net_amount,
        currency=currency,
        order_number=order_number,
        net_amount_account_currency=net_amount_account,
        balance=balance,
        balance_currency=balance_currency,
        raw_data=row,
        parsing_errors=errors,
    )


def parse_all_transactions(portfolio_id: int, raw_rows: list[tuple[int, str]]) -> list[Transaction]:
    """
    Parse all raw CSV rows for a portfolio into Transaction objects.

    Args:
        portfolio_id: Portfolio ID
        raw_rows: List of (row_index, data_json) tuples from database

    Returns:
        List of Transaction objects, sorted by date (oldest first)
    """
    logger.info(f"Parsing {len(raw_rows)} transactions for portfolio {portfolio_id}")

    transactions = []
    parse_errors = 0

    for row_index, data_json in raw_rows:
        try:
            txn = parse_transaction_from_json(portfolio_id, row_index, data_json)
            transactions.append(txn)

            # Log parsing errors within the transaction
            if txn.parsing_errors:
                logger.warning(
                    f"Row {row_index} had {len(txn.parsing_errors)} parsing issues: "
                    f"{', '.join(txn.parsing_errors)}"
                )

        except Exception as e:
            parse_errors += 1
            logger.error(f"Failed to parse row {row_index}: {e}")

            # Show detailed traceback for first few errors
            if parse_errors <= 3:
                import traceback

                traceback.print_exc()

            continue

    # Summary logging
    success_count = len(transactions)
    total = len(raw_rows)
    logger.info(f"Parsing complete: {success_count}/{total} successful " f"({parse_errors} failed)")

    # Sort by date (oldest first) for proper position tracking
    transactions.sort(key=lambda t: t.date)

    return transactions


def validate_csv_structure(df: pd.DataFrame) -> tuple[bool, list[str]]:
    """
    Validate CSV structure before parsing.

    Checks for required columns and data quality.

    Args:
        df: DataFrame from CSV

    Returns:
        Tuple of (is_valid, list_of_warnings)
    """
    warnings = []

    # Required columns
    required = ["Date", "Transaction"]
    missing_required = [col for col in required if col not in df.columns]

    if missing_required:
        return False, [f"Missing required columns: {', '.join(missing_required)}"]

    # Recommended columns
    recommended = ["ISIN", "Symbol", "Quantity", "Unit price", "Net Amount"]
    missing_recommended = [col for col in recommended if col not in df.columns]

    if missing_recommended:
        warnings.append(f"Missing recommended columns: {', '.join(missing_recommended)}")

    # Check for empty DataFrame
    if len(df) == 0:
        warnings.append("CSV file is empty")

    # Check for all-null columns
    all_null_cols = df.columns[df.isnull().all()].tolist()
    if all_null_cols:
        warnings.append(f"These columns are completely empty: {', '.join(all_null_cols)}")

    return True, warnings


__all__ = [
    "parse_transaction_from_json",
    "parse_all_transactions",
    "validate_csv_structure",
]
