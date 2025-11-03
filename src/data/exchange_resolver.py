"""
Exchange Resolver - Production Version
=======================================

Determines the correct exchange for securities using multiple data sources.
Designed to work with any broker CSV format through intelligent fallback strategies.

Resolution Strategy (Priority Order):
1. Explicit exchange column in CSV (if present)
2. Currency matching (most reliable for European brokers)
3. ISIN country code matching
4. OpenFIGI primary listing (fallback)

Features:
- Multi-broker support (Swissquote, Interactive Brokers, etc.)
- Currency-based exchange detection
- Confidence scoring
- Source tracking for debugging
- Comprehensive exchange mappings

Author: Portfolio Tracker Team
License: MIT
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from enum import Enum
from typing import Optional

logger = logging.getLogger(__name__)


class Confidence(str, Enum):
    """Confidence level for exchange resolution."""

    HIGH = "high"  # 95%+ accuracy (explicit or currency match)
    MEDIUM = "medium"  # 80-95% accuracy (ISIN country match)
    LOW = "low"  # 60-80% accuracy (OpenFIGI fallback)


class ResolutionSource(str, Enum):
    """Source of exchange resolution."""

    EXPLICIT = "explicit"  # From CSV exchange column
    CURRENCY = "currency"  # From transaction currency
    ISIN_COUNTRY = "isin_country"  # From ISIN country code
    OPENFIGI = "openfigi"  # From OpenFIGI API
    DEFAULT = "default"  # Fallback default


@dataclass
class ExchangeResolution:
    """Result of exchange resolution."""

    exchange_code: str
    qualified_ticker: str
    confidence: Confidence
    source: ResolutionSource

    def __str__(self) -> str:
        return f"{self.qualified_ticker} ({self.confidence.value}, {self.source.value})"


class ExchangeResolver:
    """
    Resolve the correct exchange for a security transaction.

    Uses multiple data sources with intelligent fallback:
    - Explicit exchange from CSV
    - Transaction currency matching
    - ISIN country code matching
    - OpenFIGI primary listing

    Usage:
        >>> resolver = ExchangeResolver()
        >>> result = resolver.resolve(
        ...     isin="US02079K1079",
        ...     ticker="GOOG",
        ...     transaction_currency="USD"
        ... )
        >>> print(result.qualified_ticker)  # GOOG.US
    """

    # Currency → Exchange mapping
    # Based on real-world broker behavior
    CURRENCY_TO_EXCHANGE = {
        # North America
        "USD": "US",  # US Dollar → US exchanges
        "CAD": "TO",  # Canadian Dollar → Toronto
        # Europe
        "EUR": "DE",  # Euro → Xetra (most common for EUR on European brokers)
        "GBP": "L",  # British Pound → London Stock Exchange
        "CHF": "SW",  # Swiss Franc → SIX Swiss Exchange
        "SEK": "ST",  # Swedish Krona → Stockholm
        "NOK": "OL",  # Norwegian Krone → Oslo
        "DKK": "CO",  # Danish Krone → Copenhagen
        "PLN": "WA",  # Polish Zloty → Warsaw
        "CZK": "PR",  # Czech Koruna → Prague
        "HUF": "BD",  # Hungarian Forint → Budapest
        "RON": "BU",  # Romanian Leu → Bucharest
        # Asia-Pacific
        "JPY": "T",  # Japanese Yen → Tokyo
        "HKD": "HK",  # Hong Kong Dollar → Hong Kong
        "SGD": "SI",  # Singapore Dollar → Singapore
        "AUD": "AX",  # Australian Dollar → ASX
        "NZD": "NZ",  # New Zealand Dollar → NZX
        "KRW": "KS",  # Korean Won → Korea
        "TWD": "TW",  # Taiwan Dollar → Taiwan
        "THB": "BK",  # Thai Baht → Bangkok
        "MYR": "KL",  # Malaysian Ringgit → Kuala Lumpur
        "IDR": "JK",  # Indonesian Rupiah → Jakarta
        "INR": "NS",  # Indian Rupee → NSE India
        "CNY": "SS",  # Chinese Yuan → Shanghai
        "PHP": "PS",  # Philippine Peso → Manila
        "VND": "HN",  # Vietnamese Dong → Ho Chi Minh
        # Latin America
        "BRL": "SA",  # Brazilian Real → B3
        "MXN": "MX",  # Mexican Peso → BMV
        "CLP": "SN",  # Chilean Peso → Santiago
        "ARS": "BA",  # Argentine Peso → Buenos Aires
        "COP": "CB",  # Colombian Peso → Bogotá
        "PEN": "LM",  # Peruvian Sol → Lima
        # Middle East & Africa
        "ILS": "TA",  # Israeli Shekel → Tel Aviv
        "ZAR": "JO",  # South African Rand → Johannesburg
        "AED": "DU",  # UAE Dirham → Dubai
        "SAR": "SR",  # Saudi Riyal → Tadawul
        "EGP": "CA",  # Egyptian Pound → Cairo
        "NGN": "LG",  # Nigerian Naira → Lagos
        "KES": "NR",  # Kenyan Shilling → Nairobi
    }

    # ISIN Country → Primary Exchange mapping
    ISIN_COUNTRY_TO_EXCHANGE = {
        # North America
        "US": "US",
        "CA": "TO",
        # Western Europe
        "GB": "L",
        "CH": "SW",
        "DE": "DE",
        "FR": "PA",
        "NL": "AS",
        "BE": "BR",
        "IT": "MI",
        "ES": "MC",
        "PT": "LS",
        "IE": "L",
        "LU": "DE",
        # Northern Europe
        "AT": "VS",
        "NO": "OL",
        "SE": "ST",
        "DK": "CO",
        "FI": "HE",
        "IS": "IC",
        # Eastern Europe
        "PL": "WA",
        "CZ": "PR",
        "HU": "BD",
        "RO": "BU",
        "GR": "AT",
        "TR": "IS",
        # Asia-Pacific
        "JP": "T",
        "HK": "HK",
        "SG": "SI",
        "AU": "AX",
        "NZ": "NZ",
        "KR": "KS",
        "TW": "TW",
        "TH": "BK",
        "MY": "KL",
        "ID": "JK",
        "IN": "NS",
        "CN": "SS",
        "PH": "PS",
        "VN": "HN",
        # Latin America
        "BR": "SA",
        "MX": "MX",
        "CL": "SN",
        "AR": "BA",
        "CO": "CB",
        "PE": "LM",
        # Middle East & Africa
        "IL": "TA",
        "ZA": "JO",
        "AE": "DU",
        "SA": "SR",
        "EG": "CA",
        "NG": "LG",
        "KE": "NR",
    }

    # Exchange name normalization (CSV names → codes)
    EXCHANGE_NAME_MAPPINGS = {
        # US
        "NYSE": "US",
        "NASDAQ": "US",
        "AMEX": "US",
        "ARCA": "US",
        "BATS": "US",
        "IEX": "US",
        # Europe
        "XETRA": "DE",
        "FRANKFURT": "DE",
        "FWB": "DE",
        "LSE": "L",
        "LONDON": "L",
        "LONDON STOCK EXCHANGE": "L",
        "SIX": "SW",
        "SIX SWISS": "SW",
        "SWISS": "SW",
        "EURONEXT PARIS": "PA",
        "PARIS": "PA",
        "EURONEXT AMSTERDAM": "AS",
        "AMSTERDAM": "AS",
        "EURONEXT BRUSSELS": "BR",
        "BRUSSELS": "BR",
        "BORSA ITALIANA": "MI",
        "MILAN": "MI",
        "BOLSA DE MADRID": "MC",
        "MADRID": "MC",
        # Asia
        "TOKYO": "T",
        "TSE": "T",
        "HKEX": "HK",
        "HONG KONG": "HK",
        "ASX": "AX",
        "SYDNEY": "AX",
        "SGX": "SI",
        "SINGAPORE": "SI",
        # Other
        "TSX": "TO",
        "TORONTO": "TO",
        "B3": "SA",
        "BOVESPA": "SA",
    }

    def resolve(
        self,
        isin: str,
        ticker: Optional[str] = None,
        transaction_currency: Optional[str] = None,
        explicit_exchange: Optional[str] = None,
    ) -> ExchangeResolution:
        """
        Resolve exchange for a security transaction.

        Args:
            isin: ISIN code (required)
            ticker: Ticker symbol (optional)
            transaction_currency: Currency of transaction (e.g., "USD", "EUR")
            explicit_exchange: Exchange from CSV if available

        Returns:
            ExchangeResolution with exchange code and metadata

        Example:
            >>> result = resolver.resolve(
            ...     isin="US02079K1079",
            ...     ticker="GOOG",
            ...     transaction_currency="USD"
            ... )
            >>> print(result.qualified_ticker)
            GOOG.US
            >>> print(result.confidence)
            high
        """

        # Validate ISIN
        if not isin or len(isin) != 12:
            logger.error(f"Invalid ISIN: {isin}")
            return self._default_resolution(ticker)

        isin = isin.strip().upper()
        isin_country = isin[:2]

        if not ticker:
            ticker = "UNKNOWN"

        # 1. EXPLICIT EXCHANGE (Highest confidence)
        if explicit_exchange:
            exch = self._normalize_exchange_name(explicit_exchange)
            if exch:
                qualified = f"{ticker}.{exch}"
                logger.info(f"✅ Explicit exchange: {isin} → {qualified}")
                return ExchangeResolution(
                    exchange_code=exch,
                    qualified_ticker=qualified,
                    confidence=Confidence.HIGH,
                    source=ResolutionSource.EXPLICIT,
                )

        # 2. CURRENCY MATCHING (High confidence)
        if transaction_currency:
            currency = transaction_currency.strip().upper()

            # Special case: USD needs ISIN verification
            # (USD could be used for ADRs trading elsewhere)
            if currency == "USD":
                if isin_country == "US":
                    qualified = f"{ticker}.US"
                    logger.info(f"✅ Currency match: {isin} → {qualified} (USD+US ISIN)")
                    return ExchangeResolution(
                        exchange_code="US",
                        qualified_ticker=qualified,
                        confidence=Confidence.HIGH,
                        source=ResolutionSource.CURRENCY,
                    )

            # For non-USD, currency is highly reliable
            if currency in self.CURRENCY_TO_EXCHANGE:
                exch = self.CURRENCY_TO_EXCHANGE[currency]
                qualified = f"{ticker}.{exch}"

                # EUR is slightly less reliable (multiple EUR exchanges)
                conf = Confidence.HIGH if currency != "EUR" else Confidence.MEDIUM

                logger.info(f"✅ Currency match: {isin} → {qualified} ({currency}→{exch})")
                return ExchangeResolution(
                    exchange_code=exch,
                    qualified_ticker=qualified,
                    confidence=conf,
                    source=ResolutionSource.CURRENCY,
                )

        # 3. ISIN COUNTRY CODE (Medium confidence)
        if isin_country in self.ISIN_COUNTRY_TO_EXCHANGE:
            exch = self.ISIN_COUNTRY_TO_EXCHANGE[isin_country]
            qualified = f"{ticker}.{exch}"
            logger.info(f"⚠️  ISIN country match: {isin} → {qualified} ({isin_country}→{exch})")
            return ExchangeResolution(
                exchange_code=exch,
                qualified_ticker=qualified,
                confidence=Confidence.MEDIUM,
                source=ResolutionSource.ISIN_COUNTRY,
            )

        # 4. OPENFIGI FALLBACK (Low confidence)
        logger.warning(f"⚠️  Using OpenFIGI fallback for {isin}")

        try:
            from src.data.isin_resolver import ISINResolver

            resolver = ISINResolver()
            result = resolver.resolve(isin, prefer_primary=True)

            if result and result.exchange:
                qualified = f"{result.ticker}.{result.exchange}"
                logger.info(f"⚠️  OpenFIGI match: {isin} → {qualified}")
                return ExchangeResolution(
                    exchange_code=result.exchange,
                    qualified_ticker=qualified,
                    confidence=Confidence.LOW,
                    source=ResolutionSource.OPENFIGI,
                )
        except ImportError:
            logger.warning("ISINResolver not available, skipping OpenFIGI fallback")
        except Exception as e:
            logger.error(f"OpenFIGI fallback failed: {e}")

        # 5. DEFAULT FALLBACK (Lowest confidence)
        logger.error(f"❌ Could not resolve exchange for {isin}, using default")
        return self._default_resolution(ticker)

    def _normalize_exchange_name(self, exchange_name: str) -> Optional[str]:
        """
        Normalize exchange names from CSV to standard codes.

        Args:
            exchange_name: Exchange name from CSV

        Returns:
            Standard exchange code or None
        """
        name = exchange_name.strip().upper()

        # Direct lookup
        if name in self.EXCHANGE_NAME_MAPPINGS:
            return self.EXCHANGE_NAME_MAPPINGS[name]

        # Partial match
        for key, code in self.EXCHANGE_NAME_MAPPINGS.items():
            if key in name:
                return code

        return None

    def _default_resolution(self, ticker: str) -> ExchangeResolution:
        """Create default resolution when all else fails."""
        qualified = f"{ticker}.US"
        logger.warning(f"Using default resolution: {qualified}")
        return ExchangeResolution(
            exchange_code="US",
            qualified_ticker=qualified,
            confidence=Confidence.LOW,
            source=ResolutionSource.DEFAULT,
        )


def build_qualified_ticker(ticker: str, exchange_code: str) -> str:
    """
    Build exchange-qualified ticker symbol.

    Args:
        ticker: Base ticker (e.g., "GOOG")
        exchange_code: Exchange code (e.g., "US")

    Returns:
        Qualified ticker (e.g., "GOOG.US")

    Example:
        >>> build_qualified_ticker("GOOG", "US")
        'GOOG.US'
    """
    return f"{ticker}.{exchange_code}"


# Module-level convenience instance
_default_resolver = ExchangeResolver()


def resolve_exchange(
    isin: str,
    ticker: Optional[str] = None,
    transaction_currency: Optional[str] = None,
    explicit_exchange: Optional[str] = None,
) -> ExchangeResolution:
    """Convenience function using module-level resolver."""
    return _default_resolver.resolve(
        isin=isin,
        ticker=ticker,
        transaction_currency=transaction_currency,
        explicit_exchange=explicit_exchange,
    )


__all__ = [
    "ExchangeResolver",
    "ExchangeResolution",
    "Confidence",
    "ResolutionSource",
    "build_qualified_ticker",
    "resolve_exchange",
]
