"""
Ticker Formatter - Adapt tickers for different data providers
==============================================================

Different data providers use different ticker formats:
- yfinance: US stocks without suffix (GOOG, not GOOG.US)
- OpenBB: Always with exchange suffix (GOOG.US)
- Bloomberg: Different format entirely

This module handles the conversion.
"""

from enum import Enum


class DataProvider(str, Enum):
    """Supported data providers."""

    YFINANCE = "yfinance"
    OPENBB = "openbb"
    BLOOMBERG = "bloomberg"
    ALPHA_VANTAGE = "alpha_vantage"


def format_ticker_for_provider(
    ticker: str, provider: DataProvider | str = DataProvider.OPENBB
) -> str:
    """
    Format ticker symbol for a specific data provider.

    Args:
        ticker: Qualified ticker (e.g., "GOOG.US", "HSBA.L")
        provider: Data provider to format for

    Returns:
        Formatted ticker

    Examples:
        >>> format_ticker_for_provider("GOOG.US", "yfinance")
        'GOOG'
        >>> format_ticker_for_provider("GOOG.US", "openbb")
        'GOOG.US'
        >>> format_ticker_for_provider("HSBA.L", "yfinance")
        'HSBA.L'
    """
    if not ticker:
        return ticker

    # Convert to DataProvider enum if string
    if isinstance(provider, str):
        provider = DataProvider(provider.lower())

    # Split ticker into base and exchange
    if "." in ticker:
        base, exchange = ticker.rsplit(".", 1)
    else:
        # No exchange suffix
        return ticker

    # Apply provider-specific formatting
    if provider == DataProvider.YFINANCE:
        return _format_for_yfinance(base, exchange)

    elif provider == DataProvider.OPENBB:
        return _format_for_openbb(base, exchange)

    elif provider == DataProvider.BLOOMBERG:
        return _format_for_bloomberg(base, exchange)

    elif provider == DataProvider.ALPHA_VANTAGE:
        return _format_for_alpha_vantage(base, exchange)

    else:
        # Unknown provider, return as-is
        return ticker


def _format_for_yfinance(base: str, exchange: str) -> str:
    """
    Format for yfinance.

    yfinance quirks:
    - US stocks: NO suffix (GOOG, not GOOG.US)
    - Non-US stocks: Keep suffix (HSBA.L, NESN.SW)
    - Some exchanges use different codes
    """
    # US stocks: Remove .US suffix
    if exchange == "US":
        return base

    # Non-US: Keep suffix but may need mapping
    exchange_map = {
        "L": "L",  # London - OK
        "SW": "SW",  # Swiss - OK
        "DE": "DE",  # Xetra - OK
        "PA": "PA",  # Paris - OK
        "TO": "TO",  # Toronto - OK
        "T": "T",  # Tokyo - OK
        "HK": "HK",  # Hong Kong - OK
        "AX": "AX",  # Australia - OK
        # Add more as needed
    }

    mapped_exchange = exchange_map.get(exchange, exchange)
    return f"{base}.{mapped_exchange}"


def _format_for_openbb(base: str, exchange: str) -> str:
    """
    Format for OpenBB.

    OpenBB prefers exchange-qualified tickers for all securities.
    """
    # OpenBB wants the exchange suffix
    return f"{base}.{exchange}"


def _format_for_bloomberg(base: str, exchange: str) -> str:
    """
    Format for Bloomberg.

    Bloomberg uses: TICKER EXCHANGE Equity
    Example: GOOG US Equity
    """
    exchange_map = {
        "US": "US",
        "L": "LN",  # London
        "SW": "SW",  # Swiss
        "DE": "GR",  # Germany
        "PA": "FP",  # Paris
        # Add more
    }

    mapped = exchange_map.get(exchange, exchange)
    return f"{base} {mapped} Equity"


def _format_for_alpha_vantage(base: str, exchange: str) -> str:
    """
    Format for Alpha Vantage.

    Alpha Vantage: Different formats per exchange
    """
    # US: Plain ticker
    if exchange == "US":
        return base

    # Others: Need exchange prefix
    # Example: LON:HSBA for London
    exchange_prefix_map = {
        "L": "LON",
        "SW": "SWX",
        "DE": "ETR",
        "PA": "EPA",
        "TO": "TSE",
    }

    if exchange in exchange_prefix_map:
        prefix = exchange_prefix_map[exchange]
        return f"{prefix}:{base}"

    return f"{base}.{exchange}"


def get_provider_from_string(provider_str: str) -> DataProvider:
    """
    Convert string to DataProvider enum.

    Args:
        provider_str: Provider name (case-insensitive)

    Returns:
        DataProvider enum

    Raises:
        ValueError: If provider not supported
    """
    provider_str = provider_str.lower().strip()

    # Handle common variations
    aliases = {
        "yf": DataProvider.YFINANCE,
        "yahoo": DataProvider.YFINANCE,
        "yahoo finance": DataProvider.YFINANCE,
        "obb": DataProvider.OPENBB,
        "openbb": DataProvider.OPENBB,
        "bloomberg": DataProvider.BLOOMBERG,
        "bbg": DataProvider.BLOOMBERG,
        "alphavantage": DataProvider.ALPHA_VANTAGE,
        "alpha_vantage": DataProvider.ALPHA_VANTAGE,
        "av": DataProvider.ALPHA_VANTAGE,
    }

    if provider_str in aliases:
        return aliases[provider_str]

    try:
        return DataProvider(provider_str)
    except ValueError:
        raise ValueError(
            f"Unsupported provider: {provider_str}. "
            f"Supported: {[p.value for p in DataProvider]}"
        )


# Convenience functions for each provider


def format_for_yfinance(ticker: str) -> str:
    """Format ticker for yfinance."""
    return format_ticker_for_provider(ticker, DataProvider.YFINANCE)


def format_for_openbb(ticker: str) -> str:
    """Format ticker for OpenBB."""
    return format_ticker_for_provider(ticker, DataProvider.OPENBB)


def format_for_bloomberg(ticker: str) -> str:
    """Format ticker for Bloomberg."""
    return format_ticker_for_provider(ticker, DataProvider.BLOOMBERG)


def format_for_alpha_vantage(ticker: str) -> str:
    """Format ticker for Alpha Vantage."""
    return format_ticker_for_provider(ticker, DataProvider.ALPHA_VANTAGE)


__all__ = [
    "DataProvider",
    "format_ticker_for_provider",
    "format_for_yfinance",
    "format_for_openbb",
    "format_for_bloomberg",
    "format_for_alpha_vantage",
    "get_provider_from_string",
]
