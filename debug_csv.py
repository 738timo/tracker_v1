#!/usr/bin/env python3
"""
Debug script to diagnose CSV parsing issues.
Run this to see exactly what's being parsed from your CSV.
"""

import json

from src.modules import portfolio_store
from src.modules.bootstrap import ensure_schema


def main():
    print("=" * 80)
    print("CSV PARSING DIAGNOSTIC")
    print("=" * 80)

    ensure_schema()

    # Get first portfolio
    portfolios = portfolio_store.list_portfolios()
    if not portfolios:
        print("❌ No portfolios found! Upload CSV first.")
        return

    portfolio_id = int(portfolios[0]["value"])
    print(f"\n✓ Testing with portfolio: {portfolios[0]['label']} (ID: {portfolio_id})\n")

    # Get raw JSON rows
    raw_rows = portfolio_store.get_raw_transactions(portfolio_id)
    print(f"✓ Found {len(raw_rows)} raw rows in database\n")

    if not raw_rows:
        print("❌ No transactions found! Upload CSV first.")
        return

    # Parse first row to see what's happening
    print("-" * 80)
    print("FIRST ROW (RAW JSON):")
    print("-" * 80)

    first_row_index, first_row_json = raw_rows[0]
    first_row_data = json.loads(first_row_json)

    print(f"Row Index: {first_row_index}")
    print("\nColumn Names Found:")
    for i, key in enumerate(first_row_data.keys(), 1):
        print(f"  {i}. '{key}'")

    print("\nFirst Row Data:")
    for key, value in first_row_data.items():
        print(f"  {key}: {repr(value)}")

    # Try to parse it
    print("\n" + "-" * 80)
    print("PARSING TEST:")
    print("-" * 80)

    from src.modules.parser import parse_transaction_from_json

    try:
        txn = parse_transaction_from_json(portfolio_id, first_row_index, first_row_json)
        print("✓ Successfully parsed!")
        print(f"\n  Date: {txn.date}")
        print(f"  Type: {txn.transaction_type}")
        print(f"  Symbol: {txn.symbol}")
        print(f"  Name: {txn.name}")
        print(f"  Quantity: {txn.quantity}")
        print(f"  Unit Price: {txn.unit_price}")
        print(f"  Net Amount: {txn.net_amount}")
        print(f"  Currency: {txn.currency}")

        if txn.parsing_errors:
            print("\n⚠️  Parsing Errors:")
            for err in txn.parsing_errors:
                print(f"    - {err}")

    except Exception as e:
        print(f"❌ PARSING FAILED: {e}")
        import traceback

        traceback.print_exc()

    # Try parsing all transactions
    print("\n" + "-" * 80)
    print("PARSING ALL TRANSACTIONS:")
    print("-" * 80)

    try:
        transactions = portfolio_store.get_transactions(portfolio_id)
        print(f"✓ Parsed {len(transactions)} transactions")

        # Count by type
        from collections import Counter

        type_counts = Counter(txn.transaction_type for txn in transactions)

        print("\nTransaction Type Breakdown:")
        for txn_type, count in type_counts.most_common():
            print(f"  {txn_type.value}: {count}")

        # Show first 3 transactions
        print("\nFirst 3 Transactions:")
        for i, txn in enumerate(transactions[:3], 1):
            print(
                f"\n  {i}. {txn.date.strftime('%Y-%m-%d')} | "
                f"{txn.transaction_type.value:15} | "
                f"{txn.symbol or '(none)':8} | "
                f"{txn.net_amount:>10.2f} {txn.currency}"
            )
            if txn.parsing_errors:
                print(f"     Errors: {', '.join(txn.parsing_errors)}")

    except Exception as e:
        print(f"❌ FAILED: {e}")
        import traceback

        traceback.print_exc()

    print("\n" + "=" * 80)


if __name__ == "__main__":
    main()
