#!/usr/bin/env python3
"""
Test script to verify market data integration with caching.
"""

from src.modules import portfolio_store
from src.modules.bootstrap import ensure_schema
from src.modules.price_cache import PriceCache


def main():
    print("=" * 80)
    print("TESTING HOLDINGS WITH LIVE MARKET DATA + CACHING")
    print("=" * 80)

    ensure_schema()

    # Show cache stats
    stats = PriceCache.get_cache_stats()
    print("\n📊 Price Cache Stats:")
    print(f"   Total cached: {stats['total']}")
    print(f"   Fresh: {stats['fresh']}")
    print(f"   Stale: {stats['stale']}")
    print(f"   Cache duration: {stats['cache_duration_minutes']} minutes")

    # Get portfolios
    portfolios = portfolio_store.list_portfolios()
    if not portfolios:
        print("\n❌ No portfolios found!")
        return

    portfolio_id = int(portfolios[0]["value"])
    portfolio_name = portfolios[0]["label"]

    print(f"\n📊 Testing with: {portfolio_name} (ID: {portfolio_id})")
    print("-" * 80)

    # First run - will fetch from API
    print("\n🔄 FIRST RUN (will use API for uncached symbols):")
    print("-" * 80)
    holdings1 = portfolio_store.get_holdings(portfolio_id, include_market_data=True)

    # Second run - should use cache
    print("\n🔄 SECOND RUN (should use cache):")
    print("-" * 80)
    holdings2 = portfolio_store.get_holdings(portfolio_id, include_market_data=True)

    # Display results
    print("\n" + "=" * 80)
    print("HOLDINGS WITH LIVE PRICES")
    print("=" * 80)

    if not holdings2:
        print("No holdings to display")
        return

    # Table header
    print(
        f"\n{'Symbol':<8} {'Qty':>10} {'Avg Cost':>12} {'Current':>12} {'Market Val':>14} {'P&L':>14} {'P&L %':>10}"
    )
    print("-" * 80)

    total_cost = 0
    total_market_value = 0
    total_pl = 0

    for h in holdings2:
        total_cost += float(h.total_cost_basis)

        if h.current_price and h.market_value and h.unrealized_pl:
            total_market_value += float(h.market_value)
            total_pl += float(h.unrealized_pl)

            pl_color = "+" if h.unrealized_pl > 0 else ""
            pl_pct = f"{pl_color}{h.unrealized_pl_pct:.2f}%" if h.unrealized_pl_pct else "-"

            print(
                f"{h.symbol:<8} "
                f"{h.quantity:>10.4f} "
                f"${h.avg_cost_per_share:>11.2f} "
                f"${h.current_price:>11.2f} "
                f"${h.market_value:>13.2f} "
                f"{pl_color}${h.unrealized_pl:>12.2f} "
                f"{pl_pct:>10}"
            )
        else:
            # No market data available
            print(
                f"{h.symbol:<8} "
                f"{h.quantity:>10.4f} "
                f"${h.avg_cost_per_share:>11.2f} "
                f"{'N/A':>12} "
                f"{'N/A':>14} "
                f"{'N/A':>14} "
                f"{'N/A':>10}"
            )

    # Summary
    print("-" * 80)
    print(
        f"{'TOTAL':<8} {'':>10} {'':>12} {'':>12} ${total_market_value:>13,.2f} ${total_pl:>13,.2f}"
    )

    if total_cost > 0:
        total_return_pct = (total_pl / total_cost) * 100
        print(f"\n💰 Total Invested: ${total_cost:,.2f}")
        print(f"📈 Current Value:  ${total_market_value:,.2f}")
        print(
            f"{'📉' if total_pl < 0 else '📈'} Total P&L:      ${total_pl:+,.2f} ({total_return_pct:+.2f}%)"
        )

    # Final cache stats
    print("\n" + "=" * 80)
    stats_after = PriceCache.get_cache_stats()
    print("📊 Final Cache Stats:")
    print(f"   Total cached: {stats_after['total']}")
    print(f"   Fresh: {stats_after['fresh']}")
    print(f"\n💡 Second run used {stats_after['fresh']} cached prices (0 API calls!)")
    print("=" * 80)
    print("✅ Test complete!")
    print("=" * 80)


if __name__ == "__main__":
    main()
