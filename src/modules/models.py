# src/modules/models.py
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal
from enum import Enum


class TransactionType(Enum):
    """Transaction types mapped from CSV 'Transaction' column"""

    BUY = "Buy"
    SELL = "Sell"
    DIVIDEND = "Dividend"
    INTEREST = "Interest on deposits"
    FEE = "Custody Fees"
    FX_CREDIT = "Fx credit comp."
    FX_DEBIT = "Fx debit comp."
    EXCHANGE_FEE_RECTIF = "Exchange fees rectif."
    PAYMENT = "Payment"
    TWINT = "Twint"
    MERGER = "Merger"
    UNKNOWN = "Unknown"

    @classmethod
    def from_csv_value(cls, value: str | None) -> TransactionType:
        """Map CSV transaction type to enum"""
        if not value:
            return cls.UNKNOWN

        # Strip whitespace and create mapping
        value = value.strip()
        mapping = {
            "Buy": cls.BUY,
            "Sell": cls.SELL,
            "Dividend": cls.DIVIDEND,
            "Interest on deposits": cls.INTEREST,
            "Custody Fees": cls.FEE,
            "Fx credit comp.": cls.FX_CREDIT,
            "Fx debit comp.": cls.FX_DEBIT,
            "Exchange fees rectif.": cls.EXCHANGE_FEE_RECTIF,
            "Payment": cls.PAYMENT,
            "Twint": cls.TWINT,
            "Merger": cls.MERGER,
        }

        result = mapping.get(value, cls.UNKNOWN)

        # Debug unknown types
        if result == cls.UNKNOWN and value:
            print(f"⚠️  Unknown transaction type: '{value}'")

        return result


@dataclass
class Portfolio:
    """Portfolio containing transactions and holdings"""

    id: int
    name: str
    created_at: datetime | None = None
    base_currency: str = "USD"  # Default, can be configurable later


@dataclass
class Transaction:
    """Parsed transaction from CSV row"""

    # Identity
    portfolio_id: int
    row_index: int

    # Core fields from CSV
    date: datetime
    transaction_type: TransactionType
    symbol: str | None
    name: str | None
    isin: str | None

    # Financial data
    quantity: Decimal
    unit_price: Decimal
    costs: Decimal
    accrued_interest: Decimal
    net_amount: Decimal
    currency: str

    # Additional fields
    order_number: str | None = None
    net_amount_account_currency: Decimal | None = None
    balance: Decimal | None = None
    balance_currency: str | None = None

    # Metadata
    raw_data: dict = field(default_factory=dict)
    parsing_errors: list[str] = field(default_factory=list)

    @property
    def is_buy(self) -> bool:
        return self.transaction_type == TransactionType.BUY

    @property
    def is_sell(self) -> bool:
        return self.transaction_type == TransactionType.SELL

    @property
    def is_dividend(self) -> bool:
        return self.transaction_type == TransactionType.DIVIDEND

    @property
    def is_fee(self) -> bool:
        return self.transaction_type in (TransactionType.FEE, TransactionType.EXCHANGE_FEE_RECTIF)

    @property
    def is_cash_flow(self) -> bool:
        """Payment, interest, or FX adjustments"""
        return self.transaction_type in (
            TransactionType.PAYMENT,
            TransactionType.INTEREST,
            TransactionType.FX_CREDIT,
            TransactionType.FX_DEBIT,
            TransactionType.TWINT,
        )

    @property
    def affects_holdings(self) -> bool:
        """Does this transaction change position quantities?"""
        return self.transaction_type in (
            TransactionType.BUY,
            TransactionType.SELL,
            TransactionType.MERGER,
        )


@dataclass
class Holding:
    """Aggregated position for a symbol in a portfolio"""

    portfolio_id: int
    symbol: str
    name: str | None
    isin: str | None

    # Position data
    quantity: Decimal
    avg_cost_per_share: Decimal
    total_cost_basis: Decimal
    currency: str

    # Market data (to be filled later with real-time prices)
    current_price: Decimal | None = None
    market_value: Decimal | None = None
    unrealized_pl: Decimal | None = None
    unrealized_pl_pct: Decimal | None = None

    # Calculated from transactions
    total_dividends_received: Decimal = Decimal("0")
    total_fees_paid: Decimal = Decimal("0")

    # Metadata
    first_purchase_date: datetime | None = None
    last_transaction_date: datetime | None = None

    @property
    def weight(self) -> Decimal | None:
        """Position weight in portfolio (requires portfolio total value)"""
        # Will be calculated at portfolio level
        return None
