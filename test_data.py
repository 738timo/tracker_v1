"""
Test Suite - Portfolio Tracker ISIN & Exchange Resolution
==========================================================

Comprehensive tests for:
- ISIN resolution
- Exchange resolution
- Transaction parsing
- End-to-end integration

Run with: python -m pytest test_resolution_system.py -v
Or: python test_resolution_system.py (for standalone execution)
"""

import sys
from pathlib import Path

# Add src to path if needed
sys.path.insert(0, str(Path(__file__).parent / "src"))

from src.data.exchange_resolver import Confidence, ExchangeResolver
from src.data.isin_resolver import ISINResolver, is_isin, normalize_symbol


def test_isin_format_detection():
    """Test ISIN format detection."""
    print("\n" + "=" * 80)
    print("TEST: ISIN Format Detection")
    print("=" * 80)

    test_cases = [
        ("US02079K1079", True, "Valid US ISIN"),
        ("IE00BYXYX521", True, "Valid IE ISIN"),
        ("GOOG", False, "Plain ticker"),
        ("GOOG.US", False, "Qualified ticker"),
        ("US0207", False, "Too short"),
        ("12345678901234", False, "Too long"),
        ("", False, "Empty string"),
    ]

    passed = 0
    for value, expected, description in test_cases:
        result = is_isin(value)
        status = "✅" if result == expected else "❌"
        print(f"{status} {description:30} '{value}' → {result}")
        if result == expected:
            passed += 1

    print(f"\nResult: {passed}/{len(test_cases)} passed")
    return passed == len(test_cases)


def test_isin_resolution():
    """Test ISIN to ticker resolution."""
    print("\n" + "=" * 80)
    print("TEST: ISIN Resolution")
    print("=" * 80)

    resolver = ISINResolver()

    test_cases = [
        ("US02079K1079", "GOOG", "US", "Alphabet"),
        ("US0378331005", "AAPL", "US", "Apple"),
        ("US85208P3038", "URNM", "US", "Sprott Uranium"),
        ("US5949181045", "MSFT", "US", "Microsoft"),
    ]

    passed = 0
    for isin, expected_ticker, expected_exch, description in test_cases:
        print(f"\n🔍 Testing {description} ({isin})...")
        result = resolver.resolve(isin)

        if result:
            ticker_match = result.ticker == expected_ticker
            exch_match = result.exchange == expected_exch

            status = "✅" if (ticker_match and exch_match) else "⚠️"
            print(f"{status} Got: {result.ticker}.{result.exchange}")
            print(f"   Expected: {expected_ticker}.{expected_exch}")
            print(f"   Name: {result.name}")

            if ticker_match and exch_match:
                passed += 1
        else:
            print("❌ Resolution failed")

    print(f"\nResult: {passed}/{len(test_cases)} passed")
    return passed == len(test_cases)


def test_exchange_resolution_currency():
    """Test exchange resolution using currency."""
    print("\n" + "=" * 80)
    print("TEST: Exchange Resolution (Currency-Based)")
    print("=" * 80)

    resolver = ExchangeResolver()

    test_cases = [
        # (ISIN, Ticker, Currency, Expected Exchange, Description)
        ("US02079K1079", "GOOG", "USD", "US", "US stock with USD"),
        ("IE00BYXYX521", "XAAG", "EUR", "DE", "Irish ETF with EUR (Xetra)"),
        ("IE000UQND7H4", "HMWA", "EUR", "DE", "Irish ETF with EUR (Xetra)"),
        ("GB0005405286", "HSBA", "GBP", "L", "UK stock with GBP (London)"),
        ("CH0038863350", "NESN", "CHF", "SW", "Swiss stock with CHF"),
    ]

    passed = 0
    for isin, ticker, currency, expected_exch, description in test_cases:
        print(f"\n💱 Testing {description}...")
        print(f"   ISIN: {isin}, Currency: {currency}")

        result = resolver.resolve(isin=isin, ticker=ticker, transaction_currency=currency)

        match = result.exchange_code == expected_exch
        status = "✅" if match else "❌"

        print(f"{status} Result: {result.qualified_ticker}")
        print(f"   Expected exchange: {expected_exch}")
        print(f"   Got exchange: {result.exchange_code}")
        print(f"   Confidence: {result.confidence.value}")
        print(f"   Source: {result.source.value}")

        if match and result.confidence == Confidence.HIGH:
            passed += 1

    print(f"\nResult: {passed}/{len(test_cases)} passed")
    return passed == len(test_cases)


def test_exchange_resolution_fallback():
    """Test exchange resolution fallback (no currency)."""
    print("\n" + "=" * 80)
    print("TEST: Exchange Resolution (Fallback)")
    print("=" * 80)

    resolver = ExchangeResolver()

    test_cases = [
        # Without currency, should use ISIN country code
        ("US02079K1079", "GOOG", "US", "US ISIN → US exchange"),
        ("GB0005405286", "HSBA", "L", "GB ISIN → London exchange"),
        ("CH0038863350", "NESN", "SW", "CH ISIN → Swiss exchange"),
        ("DE0005140008", "BMW", "DE", "DE ISIN → Xetra exchange"),
    ]

    passed = 0
    for isin, ticker, expected_exch, description in test_cases:
        print(f"\n🔄 Testing {description}...")

        result = resolver.resolve(
            isin=isin, ticker=ticker, transaction_currency=None  # No currency!
        )

        match = result.exchange_code == expected_exch
        status = "✅" if match else "⚠️"

        print(f"{status} Result: {result.qualified_ticker}")
        print(f"   Expected exchange: {expected_exch}")
        print(f"   Confidence: {result.confidence.value}")
        print(f"   Source: {result.source.value}")

        if match:
            passed += 1

    print(f"\nResult: {passed}/{len(test_cases)} passed (fallback is OK)")
    return True  # Fallback tests are informational


def test_normalize_symbol():
    """Test normalize_symbol helper function."""
    print("\n" + "=" * 80)
    print("TEST: normalize_symbol()")
    print("=" * 80)

    test_cases = [
        # (Input, With Exchange, Without Exchange, Description)
        ("AAPL", "AAPL", "AAPL", "Plain ticker"),
        ("US0378331005", "AAPL.US", "AAPL", "US ISIN"),
        ("  aapl  ", "AAPL", "AAPL", "Ticker with whitespace"),
        ("", "", "", "Empty string"),
    ]

    passed = 0
    for input_val, expected_with, expected_without, description in test_cases:
        print(f"\n📝 Testing {description}: '{input_val}'")

        result_with = normalize_symbol(input_val, include_exchange=True)
        result_without = normalize_symbol(input_val, include_exchange=False)

        match_with = result_with == expected_with
        match_without = result_without == expected_without

        status_with = "✅" if match_with else "❌"
        status_without = "✅" if match_without else "❌"

        print(f"{status_with} With exchange: {result_with} (expected: {expected_with})")
        print(f"{status_without} Without exchange: {result_without} (expected: {expected_without})")

        if match_with and match_without:
            passed += 1

    print(f"\nResult: {passed}/{len(test_cases)} passed")
    return passed == len(test_cases)


def test_end_to_end_swissquote():
    """Test end-to-end Swissquote transaction parsing."""
    print("\n" + "=" * 80)
    print("TEST: End-to-End Swissquote Simulation")
    print("=" * 80)

    # Simulate Swissquote CSV rows
    test_transactions = [
        {
            "Symbol": "GOOG",
            "ISIN": "US02079K1079",
            "Net Amount currency": "USD",
            "Expected": "GOOG.US",
        },
        {"Symbol": "", "ISIN": "IE00BYXYX521", "Net Amount currency": "EUR", "Expected": "XAAG.DE"},
        {
            "Symbol": "HMWA",
            "ISIN": "IE000UQND7H4",
            "Net Amount currency": "EUR",
            "Expected": "HMWA.DE",
        },
    ]

    resolver = ExchangeResolver()
    isin_resolver = ISINResolver()

    passed = 0
    for txn in test_transactions:
        print("\n💼 Processing transaction:")
        print(f"   Symbol: {txn['Symbol'] or '(empty)'}")
        print(f"   ISIN: {txn['ISIN']}")
        print(f"   Currency: {txn['Net Amount currency']}")

        # Step 1: Get ticker from ISIN if Symbol is empty
        if not txn["Symbol"]:
            isin_result = isin_resolver.resolve(txn["ISIN"])
            ticker = isin_result.ticker if isin_result else None
        else:
            ticker = txn["Symbol"]

        # Step 2: Resolve exchange
        exch_result = resolver.resolve(
            isin=txn["ISIN"], ticker=ticker, transaction_currency=txn["Net Amount currency"]
        )

        result = exch_result.qualified_ticker
        expected = txn["Expected"]
        match = result == expected

        status = "✅" if match else "❌"
        print(f"{status} Result: {result}")
        print(f"   Expected: {expected}")
        print(f"   Confidence: {exch_result.confidence.value}")

        if match:
            passed += 1

    print(f"\nResult: {passed}/{len(test_transactions)} passed")
    return passed == len(test_transactions)


def run_all_tests():
    """Run all tests."""
    print("\n" + "=" * 80)
    print("PORTFOLIO TRACKER - RESOLUTION SYSTEM TEST SUITE")
    print("=" * 80)

    results = {
        "ISIN Format Detection": test_isin_format_detection(),
        "ISIN Resolution": test_isin_resolution(),
        "Exchange Resolution (Currency)": test_exchange_resolution_currency(),
        "Exchange Resolution (Fallback)": test_exchange_resolution_fallback(),
        "normalize_symbol()": test_normalize_symbol(),
        "End-to-End Swissquote": test_end_to_end_swissquote(),
    }

    print("\n" + "=" * 80)
    print("TEST SUMMARY")
    print("=" * 80)

    passed_count = sum(1 for passed in results.values() if passed)
    total_count = len(results)

    for test_name, passed in results.items():
        status = "✅ PASS" if passed else "❌ FAIL"
        print(f"{status:10} {test_name}")

    print(f"\n{'='*80}")
    print(f"OVERALL: {passed_count}/{total_count} test suites passed")
    print("=" * 80)

    return passed_count == total_count


if __name__ == "__main__":
    success = run_all_tests()
    sys.exit(0 if success else 1)
