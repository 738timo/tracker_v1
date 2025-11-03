"""
ISIN Resolver - Production Version
===================================

Resolves ISIN codes to ticker symbols using OpenFIGI API.
Intelligently selects primary listings for securities traded on multiple exchanges.

Features:
- ISIN to ticker conversion
- Smart primary listing selection
- Exchange-qualified tickers (e.g., GOOG.US)
- Batch resolution support
- LRU caching for performance
- Comprehensive error handling

Author: Portfolio Tracker Team
License: MIT
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from functools import lru_cache
from typing import Optional

import requests

logger = logging.getLogger(__name__)


@dataclass
class ISINResolutionResult:
    """Result of ISIN resolution."""

    ticker: str
    exchange: str
    name: str
    figi: Optional[str] = None
    security_type: Optional[str] = None
    market_sector: Optional[str] = None


class ISINResolver:
    """
    Resolve ISIN codes to ticker symbols using OpenFIGI API.

    Usage:
        >>> resolver = ISINResolver()
        >>> result = resolver.resolve("US02079K1079")
        >>> print(f"{result.ticker}.{result.exchange}")  # GOOG.US
    """

    OPENFIGI_URL = "https://api.openfigi.com/v3/mapping"
    RATE_LIMIT_NO_KEY = 25  # requests per minute without API key
    RATE_LIMIT_WITH_KEY = 250  # requests per minute with API key

    def __init__(self, api_key: Optional[str] = None):
        """
        Initialize ISIN Resolver.

        Args:
            api_key: Optional OpenFIGI API key for higher rate limits
        """
        self.api_key = api_key
        self.headers = {"Content-Type": "application/json"}
        if api_key:
            self.headers["X-OPENFIGI-APIKEY"] = api_key

    @lru_cache(maxsize=1000)
    def resolve(self, isin: str, prefer_primary: bool = True) -> Optional[ISINResolutionResult]:
        """
        Resolve ISIN to ticker and exchange information.

        Args:
            isin: ISIN code (e.g., "US02079K1079")
            prefer_primary: If True, prefer primary/composite listings

        Returns:
            ISINResolutionResult or None if not found

        Example:
            >>> result = resolver.resolve("US02079K1079")
            >>> print(result.ticker, result.exchange)
            GOOG US
        """
        if not isin or not is_isin(isin):
            logger.warning(f"Invalid ISIN format: {isin}")
            return None

        isin = isin.strip().upper()
        payload = [{"idType": "ID_ISIN", "idValue": isin}]

        try:
            response = requests.post(
                self.OPENFIGI_URL, json=payload, headers=self.headers, timeout=10
            )

            if response.status_code == 200:
                data = response.json()

                if not data or len(data) == 0:
                    logger.warning(f"Empty response from OpenFIGI for {isin}")
                    return None

                # Check for error in response
                if "error" in data[0]:
                    error_msg = data[0].get("error", "Unknown error")
                    logger.warning(f"OpenFIGI error for {isin}: {error_msg}")
                    return None

                # Get matches
                if "data" not in data[0] or len(data[0]["data"]) == 0:
                    logger.warning(f"No data returned from OpenFIGI for {isin}")
                    return None

                matches = data[0]["data"]
                logger.debug(f"Found {len(matches)} listings for {isin}")

                # Select best match
                if prefer_primary and len(matches) > 1:
                    result = self._select_primary_listing(matches, isin)
                else:
                    result = matches[0]

                return ISINResolutionResult(
                    ticker=result.get("ticker", ""),
                    exchange=result.get("exchCode", ""),
                    name=result.get("name", ""),
                    figi=result.get("compositeFIGI") or result.get("figi"),
                    security_type=result.get("securityType"),
                    market_sector=result.get("marketSector"),
                )

            elif response.status_code == 429:
                logger.error("OpenFIGI rate limit exceeded")
                return None

            else:
                logger.error(f"OpenFIGI HTTP {response.status_code}: {response.text}")
                return None

        except requests.exceptions.Timeout:
            logger.error(f"OpenFIGI timeout for {isin}")
            return None
        except requests.exceptions.RequestException as e:
            logger.error(f"OpenFIGI request error for {isin}: {e}")
            return None
        except Exception as e:
            logger.error(f"Unexpected error resolving {isin}: {e}")
            return None

    def resolve_batch(self, isins: list[str]) -> dict[str, Optional[ISINResolutionResult]]:
        """
        Resolve multiple ISINs in batch (more efficient).

        Args:
            isins: List of ISIN codes (max 100 per request)

        Returns:
            Dict mapping ISIN -> ISINResolutionResult or None

        Example:
            >>> isins = ["US02079K1079", "US0378331005"]
            >>> results = resolver.resolve_batch(isins)
            >>> for isin, result in results.items():
            ...     if result:
            ...         print(f"{isin} → {result.ticker}")
        """
        if not isins:
            return {}

        # Split into batches of 100 (OpenFIGI limit)
        results = {}
        for i in range(0, len(isins), 100):
            batch = isins[i : i + 100]
            batch_results = self._resolve_batch_internal(batch)
            results.update(batch_results)

        return results

    def _resolve_batch_internal(
        self, isins: list[str]
    ) -> dict[str, Optional[ISINResolutionResult]]:
        """Internal batch resolution (max 100 ISINs)."""
        payload = [{"idType": "ID_ISIN", "idValue": isin.strip().upper()} for isin in isins]

        results = {}

        try:
            response = requests.post(
                self.OPENFIGI_URL, json=payload, headers=self.headers, timeout=15
            )

            if response.status_code == 200:
                data = response.json()

                for i, isin in enumerate(isins):
                    if i >= len(data):
                        results[isin] = None
                        continue

                    item = data[i]

                    if "error" in item:
                        logger.debug(f"Error for {isin}: {item.get('error')}")
                        results[isin] = None
                    elif "data" in item and len(item["data"]) > 0:
                        matches = item["data"]
                        result = (
                            self._select_primary_listing(matches, isin)
                            if len(matches) > 1
                            else matches[0]
                        )

                        results[isin] = ISINResolutionResult(
                            ticker=result.get("ticker", ""),
                            exchange=result.get("exchCode", ""),
                            name=result.get("name", ""),
                            figi=result.get("compositeFIGI") or result.get("figi"),
                        )
                    else:
                        results[isin] = None
            else:
                logger.error(f"Batch resolve failed: HTTP {response.status_code}")
                results = {isin: None for isin in isins}

        except Exception as e:
            logger.error(f"Batch resolve error: {e}")
            results = {isin: None for isin in isins}

        return results

    @staticmethod
    def _select_primary_listing(matches: list[dict], isin: str) -> dict:
        """
        Select the primary/most relevant listing from multiple matches.

        Priority:
        1. Match ISIN country to exchange (e.g., US ISIN → US exchange)
        2. Prefer composite exchanges (aggregate of multiple venues)
        3. Prefer major primary exchanges
        4. Fall back to first match

        Args:
            matches: List of matches from OpenFIGI
            isin: Original ISIN for context

        Returns:
            Best match from the list
        """
        if len(matches) == 1:
            return matches[0]

        isin_country = isin[:2].upper()

        # ISIN country → preferred exchanges mapping
        country_preferences = {
            "US": ["US", "UN", "UW", "UA"],  # United States
            "GB": ["LN"],  # United Kingdom → London
            "CH": ["SW", "VX"],  # Switzerland
            "DE": ["GR", "GY"],  # Germany → Xetra/Frankfurt
            "FR": ["FP"],  # France → Paris
            "IE": ["LN", "ID"],  # Ireland → often London
            "NL": ["NA"],  # Netherlands → Amsterdam
            "IT": ["IM"],  # Italy → Milan
            "ES": ["SM"],  # Spain → Madrid
            "CA": ["TO", "CN"],  # Canada → Toronto
            "JP": ["JP", "JO"],  # Japan → Tokyo
            "HK": ["HK"],  # Hong Kong
            "AU": ["AU", "AT"],  # Australia → ASX
            "SG": ["SP"],  # Singapore
            "KR": ["KS"],  # South Korea
            "CN": ["SS", "SZ"],  # China → Shanghai/Shenzhen
        }

        # Priority 1: Match ISIN country to exchange
        preferred = country_preferences.get(isin_country, [])
        for match in matches:
            if match.get("exchCode") in preferred:
                logger.debug(f"Selected {match.get('exchCode')} for {isin} (country match)")
                return match

        # Priority 2: Prefer composite exchanges (2-letter codes)
        composite = [m for m in matches if len(m.get("exchCode", "XXX")) == 2]
        if composite:
            logger.debug(f"Selected composite exchange for {isin}")
            return composite[0]

        # Priority 3: Prefer major primary exchanges
        major_exchanges = ["US", "LN", "SW", "GR", "FP", "TO", "JP", "HK", "AU"]
        for exch in major_exchanges:
            for match in matches:
                if match.get("exchCode") == exch:
                    logger.debug(f"Selected major exchange {exch} for {isin}")
                    return match

        # Priority 4: Fall back to first match
        logger.debug(f"Using first match for {isin}")
        return matches[0]


def normalize_symbol(value: str, include_exchange: bool = True) -> str:
    """
    Convert ISIN to exchange-qualified ticker if detected.

    Args:
        value: Symbol or ISIN code
        include_exchange: If True, return ticker.exchange format

    Returns:
        Ticker symbol (optionally with exchange suffix)

    Example:
        >>> normalize_symbol("US02079K1079")
        'GOOG.US'
        >>> normalize_symbol("AAPL")
        'AAPL'
        >>> normalize_symbol("US02079K1079", include_exchange=False)
        'GOOG'
    """
    if not value:
        return value

    value = str(value).strip().upper()

    # Check if it's an ISIN
    if not is_isin(value):
        return value

    # Resolve ISIN
    logger.info(f"🔍 Detected ISIN: {value}, resolving...")
    resolver = ISINResolver()
    result = resolver.resolve(value, prefer_primary=True)

    if not result or not result.ticker:
        logger.warning(f"⚠️  Could not resolve ISIN: {value}")
        return value

    # Build qualified ticker
    if include_exchange and result.exchange:
        qualified = build_qualified_ticker(result.ticker, result.exchange)
        logger.info(f"✅ Resolved {value} → {qualified}")
        return qualified
    else:
        logger.info(f"✅ Resolved {value} → {result.ticker}")
        return result.ticker


def build_qualified_ticker(ticker: str, exchange_code: str) -> str:
    """
    Build exchange-qualified ticker symbol.

    Maps OpenFIGI exchange codes to standard suffixes.

    Args:
        ticker: Base ticker (e.g., "GOOG")
        exchange_code: OpenFIGI exchange code (e.g., "US")

    Returns:
        Qualified ticker (e.g., "GOOG.US")

    Example:
        >>> build_qualified_ticker("GOOG", "US")
        'GOOG.US'
        >>> build_qualified_ticker("HSBA", "LN")
        'HSBA.L'
    """
    # Exchange code mapping (OpenFIGI → yfinance/OpenBB format)
    exchange_map = {
        # North America
        "US": "US",
        "UN": "US",
        "UW": "US",
        "UA": "US",
        "UP": "US",
        "TO": "TO",
        "CN": "TO",
        "CV": "V",
        # Europe
        "LN": "L",
        "SW": "SW",
        "VX": "SW",
        "GR": "DE",
        "GY": "DE",
        "FP": "PA",
        "NA": "AS",
        "BB": "BR",
        "PL": "LS",
        "IM": "MI",
        "SM": "MC",
        "NO": "OL",
        "SS": "ST",
        "DC": "CO",
        "FH": "HE",
        # Asia-Pacific
        "JP": "T",
        "JO": "T",
        "HK": "HK",
        "SP": "SI",
        "AU": "AX",
        "AT": "AX",
        "KS": "KS",
        "KQ": "KQ",
    }

    suffix = exchange_map.get(exchange_code, exchange_code)
    return f"{ticker}.{suffix}"


def is_isin(value: str) -> bool:
    """
    Check if a string is in ISIN format.

    ISIN format: 2 letters + 10 alphanumeric (12 total)

    Args:
        value: String to check

    Returns:
        True if valid ISIN format

    Example:
        >>> is_isin("US02079K1079")
        True
        >>> is_isin("GOOG")
        False
    """
    if not value:
        return False

    value = str(value).strip()

    # Check format: 2 letters + 10 alphanumeric = 12 chars
    return len(value) == 12 and value[:2].isalpha() and value[2:].isalnum()


# Module-level convenience instance
_default_resolver = ISINResolver()


def resolve_isin(isin: str) -> Optional[ISINResolutionResult]:
    """Convenience function using module-level resolver."""
    return _default_resolver.resolve(isin)


__all__ = [
    "ISINResolver",
    "ISINResolutionResult",
    "normalize_symbol",
    "build_qualified_ticker",
    "is_isin",
    "resolve_isin",
]
