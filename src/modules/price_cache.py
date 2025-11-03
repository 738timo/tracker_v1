# src/modules/price_cache.py
"""
Smart price caching to minimize API calls.
Stores prices in SQLite with timestamps.
"""

from __future__ import annotations

import json
from datetime import datetime, timedelta
from decimal import Decimal
from typing import Dict, List, Optional

from sqlalchemy import delete, insert, select, update

from src.modules.db import get_engine
from src.modules.schema import market_prices

# Configuration
CACHE_DURATION_MINUTES = 5  # How long prices are valid
BATCH_FETCH_THRESHOLD = 3  # If requesting 3+ symbols, use batch fetching


class PriceCache:
    """
    Intelligent price caching layer.
    Minimizes API calls by caching prices in SQLite.
    """

    @staticmethod
    def get_price(symbol: str, max_age_minutes: int = CACHE_DURATION_MINUTES) -> Optional[Decimal]:
        """
        Get cached price for a symbol.

        Args:
            symbol: Stock ticker
            max_age_minutes: Maximum age of cached price (default: 5 minutes)

        Returns:
            Decimal price if cached and fresh, None if stale or missing
        """
        with get_engine().connect() as conn:
            result = conn.execute(
                select(market_prices.c.price, market_prices.c.fetched_at).where(
                    market_prices.c.symbol == symbol.upper()
                )
            ).first()

            if not result:
                return None

            # Check if cache is still fresh
            age = datetime.utcnow() - result.fetched_at
            if age > timedelta(minutes=max_age_minutes):
                return None  # Cache is stale

            return Decimal(str(result.price))

    @staticmethod
    def get_prices_batch(
        symbols: List[str], max_age_minutes: int = CACHE_DURATION_MINUTES
    ) -> Dict[str, Decimal]:
        """
        Get cached prices for multiple symbols.

        Returns:
            Dict mapping symbol -> price (only includes fresh prices)
        """
        if not symbols:
            return {}

        symbols_upper = [s.upper() for s in symbols]
        cutoff_time = datetime.utcnow() - timedelta(minutes=max_age_minutes)

        with get_engine().connect() as conn:
            results = conn.execute(
                select(market_prices.c.symbol, market_prices.c.price, market_prices.c.fetched_at)
                .where(market_prices.c.symbol.in_(symbols_upper))
                .where(market_prices.c.fetched_at > cutoff_time)
            ).all()

        return {row.symbol: Decimal(str(row.price)) for row in results}

    @staticmethod
    def set_price(
        symbol: str,
        price: float | Decimal,
        provider: Optional[str] = None,
        raw_data: Optional[dict] = None,
    ) -> None:
        """
        Store or update price in cache.

        Args:
            symbol: Stock ticker
            price: Current price
            provider: Data provider name (e.g., 'yfinance')
            raw_data: Full quote data for debugging
        """
        symbol_upper = symbol.upper()
        price_decimal = Decimal(str(price))
        raw_json = json.dumps(raw_data) if raw_data else None

        with get_engine().begin() as conn:
            # Check if exists
            existing = conn.execute(
                select(market_prices.c.symbol).where(market_prices.c.symbol == symbol_upper)
            ).first()

            if existing:
                # Update existing
                conn.execute(
                    update(market_prices)
                    .where(market_prices.c.symbol == symbol_upper)
                    .values(
                        price=price_decimal,
                        fetched_at=datetime.utcnow(),
                        provider=provider,
                        raw_data=raw_json,
                    )
                )
            else:
                # Insert new
                conn.execute(
                    insert(market_prices).values(
                        symbol=symbol_upper,
                        price=price_decimal,
                        fetched_at=datetime.utcnow(),
                        provider=provider,
                        raw_data=raw_json,
                    )
                )

    @staticmethod
    def set_prices_batch(
        prices: Dict[str, float | Decimal], provider: Optional[str] = None
    ) -> None:
        """
        Store multiple prices at once (more efficient).

        Args:
            prices: Dict mapping symbol -> price
            provider: Data provider name
        """
        if not prices:
            return

        now = datetime.utcnow()

        with get_engine().begin() as conn:
            for symbol, price in prices.items():
                symbol_upper = symbol.upper()
                price_decimal = Decimal(str(price))

                # Check if exists
                existing = conn.execute(
                    select(market_prices.c.symbol).where(market_prices.c.symbol == symbol_upper)
                ).first()

                if existing:
                    conn.execute(
                        update(market_prices)
                        .where(market_prices.c.symbol == symbol_upper)
                        .values(price=price_decimal, fetched_at=now, provider=provider)
                    )
                else:
                    conn.execute(
                        insert(market_prices).values(
                            symbol=symbol_upper,
                            price=price_decimal,
                            fetched_at=now,
                            provider=provider,
                        )
                    )

    @staticmethod
    def clear_stale_cache(max_age_hours: int = 24) -> int:
        """
        Remove old cached prices.

        Args:
            max_age_hours: Remove prices older than this

        Returns:
            Number of rows deleted
        """
        cutoff = datetime.utcnow() - timedelta(hours=max_age_hours)

        with get_engine().begin() as conn:
            result = conn.execute(delete(market_prices).where(market_prices.c.fetched_at < cutoff))
            return result.rowcount

    @staticmethod
    def get_cache_stats() -> dict:
        """Get statistics about the price cache"""
        with get_engine().connect() as conn:
            total = conn.execute(select(market_prices.c.symbol)).all()

            if not total:
                return {
                    "total": 0,
                    "fresh": 0,
                    "stale": 0,
                    "cache_duration_minutes": CACHE_DURATION_MINUTES,
                }

            cutoff = datetime.utcnow() - timedelta(minutes=CACHE_DURATION_MINUTES)
            fresh = conn.execute(
                select(market_prices.c.symbol).where(market_prices.c.fetched_at > cutoff)
            ).all()

            return {
                "total": len(total),
                "fresh": len(fresh),
                "stale": len(total) - len(fresh),
                "cache_duration_minutes": CACHE_DURATION_MINUTES,
            }


def get_price_with_cache(symbol: str) -> Optional[Decimal]:
    """
    Get price, using cache if available, otherwise fetch from API.

    This is the main function you should use!

    Args:
        symbol: Stock ticker

    Returns:
        Price as Decimal, or None if unavailable
    """
    from src.data.market_data import MarketDataProvider

    # Try cache first
    cached_price = PriceCache.get_price(symbol)
    if cached_price is not None:
        print(f"💰 Cache HIT for {symbol}: ${cached_price}")
        return cached_price

    # Cache miss - fetch from API
    print(f"🌐 Cache MISS for {symbol} - fetching from API...")

    try:
        provider = MarketDataProvider()
        quote = provider.get_current_price(symbol)

        # Extract price
        price = None
        if isinstance(quote, dict):
            price = (
                quote.get("last_price")
                or quote.get("price")
                or quote.get("close")
                or quote.get("regularMarketPrice")
            )
        elif isinstance(quote, list) and len(quote) > 0:
            quote_data = quote[0]
            price = (
                quote_data.get("last_price") or quote_data.get("price") or quote_data.get("close")
            )

        if price:
            price_decimal = Decimal(str(price))

            # Store in cache
            PriceCache.set_price(
                symbol,
                price_decimal,
                provider=provider.price_provider,
                raw_data=quote if isinstance(quote, dict) else None,
            )

            print(f"✅ Fetched and cached {symbol}: ${price_decimal}")
            return price_decimal

        print(f"⚠️  Could not extract price for {symbol}")
        return None

    except Exception as e:
        print(f"❌ Error fetching price for {symbol}: {e}")
        return None


def get_prices_batch_with_cache(symbols: List[str]) -> Dict[str, Decimal]:
    """
    Get prices for multiple symbols, minimizing API calls.

    Strategy:
    1. Check cache for all symbols
    2. Only fetch missing/stale ones from API
    3. Return combined results

    Args:
        symbols: List of stock tickers

    Returns:
        Dict mapping symbol -> price
    """
    from src.data.market_data import MarketDataProvider

    if not symbols:
        return {}

    # Get all cached prices
    cached_prices = PriceCache.get_prices_batch(symbols)

    # Find symbols that need fetching
    missing_symbols = [s for s in symbols if s.upper() not in cached_prices]

    print(f"📊 Batch request for {len(symbols)} symbols:")
    print(f"   💰 {len(cached_prices)} from cache")
    print(f"   🌐 {len(missing_symbols)} need API fetch")

    if not missing_symbols:
        return cached_prices

    # Fetch missing prices
    provider = MarketDataProvider()
    fetched_prices = {}

    for symbol in missing_symbols:
        try:
            quote = provider.get_current_price(symbol)

            price = None

            # Handle different response formats
            if hasattr(quote, "results"):
                # OpenBB OBBject format
                results = quote.results
                if results:
                    if isinstance(results, list):
                        price_data = results[0]
                    else:
                        price_data = results

                    price = (
                        getattr(price_data, "last_price", None)
                        or getattr(price_data, "price", None)
                        or getattr(price_data, "close", None)
                        or getattr(price_data, "last", None)
                    )
            elif isinstance(quote, dict):
                # Dict format - VALUES ARE LISTS!
                # Get first item from list
                last_price = quote.get("last_price")
                regular_price = quote.get("price")
                close_price = quote.get("close")
                last = quote.get("last")

                # Extract from list if it's a list
                if last_price and isinstance(last_price, list) and len(last_price) > 0:
                    price = last_price[0]
                elif last_price:
                    price = last_price
                elif regular_price and isinstance(regular_price, list) and len(regular_price) > 0:
                    price = regular_price[0]
                elif regular_price:
                    price = regular_price
                elif close_price and isinstance(close_price, list) and len(close_price) > 0:
                    price = close_price[0]
                elif close_price:
                    price = close_price
                elif last and isinstance(last, list) and len(last) > 0:
                    price = last[0]
                elif last:
                    price = last

            elif isinstance(quote, list) and len(quote) > 0:
                quote_data = quote[0]
                price = (
                    quote_data.get("last_price")
                    or quote_data.get("price")
                    or quote_data.get("close")
                    or quote_data.get("last")
                )

            if price is not None:
                # Ensure it's a number
                if isinstance(price, str):
                    price = float(price.replace(",", ""))
                else:
                    price = float(price)

                price_decimal = Decimal(str(price))
                fetched_prices[symbol.upper()] = price_decimal
                print(f"   ✅ {symbol}: ${price_decimal}")
            else:
                print(f"   ⚠️  {symbol}: Could not extract price from quote")

        except Exception as e:
            print(f"   ❌ {symbol}: {e}")
            continue

    # Cache all fetched prices at once
    if fetched_prices:
        PriceCache.set_prices_batch(fetched_prices, provider=provider.price_provider)
        print(f"✅ Cached {len(fetched_prices)} new prices")

    # Combine cached + fetched
    return {**cached_prices, **fetched_prices}
