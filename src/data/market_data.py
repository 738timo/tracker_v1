"""
Market data provider for portfolio tracker.
Supports: stocks, ETFs, options, corporate actions (mergers, splits, dividends)

Provider mapping based on OpenBB Platform capabilities:
- Historical prices: polygon, yfinance, fmp
- Dividends: polygon, yfinance, fmp  
- Splits: fmp (primary), yfinance (fallback)
- Options: intrinio, yfinance (NOT polygon - polygon doesn't support chains endpoint)
- ETF holdings: fmp, intrinio
"""

from typing import List, Optional

import pandas as pd
from openbb import obb


class MarketDataProvider:
    """
    Unified market data interface.
    Routes to appropriate provider based on data type.
    """

    def __init__(self):
        # Check if polygon key is configured
        self.has_polygon = self._check_polygon_key()

        # Provider strategy by data type
        self.price_provider = "polygon" if self.has_polygon else "yfinance"
        self.dividends_provider = "yfinance"  # Free and reliable
        self.splits_provider = "fmp"  # FMP supports splits endpoint
        self.options_provider = "yfinance"  # yfinance supports options chains
        self.etf_provider = "fmp"  # FMP has ETF data

        print("🔧 MarketDataProvider initialized:")
        print(f"   Price data: {self.price_provider}")
        print(f"   Options: {self.options_provider}")
        print(f"   Corporate actions: {self.dividends_provider}/{self.splits_provider}")

    # ==================== PRICE DATA ====================

    def get_historical_prices(
        self,
        ticker: str,
        start_date: str,
        end_date: str,
        interval: str = "1d",  # '1d', '1h', '5m', etc.
    ) -> pd.DataFrame:
        """
        Get historical OHLCV price data.

        Args:
            ticker: Stock/ETF symbol (e.g., 'AAPL', 'SPY')
            start_date: 'YYYY-MM-DD'
            end_date: 'YYYY-MM-DD'
            interval: Time interval (default: '1d')

        Returns:
            DataFrame with columns: date, open, high, low, close, volume
        """
        try:
            result = obb.equity.price.historical(
                symbol=ticker,
                start_date=start_date,
                end_date=end_date,
                interval=interval,
                provider=self.price_provider,
            )
            df = result.to_dataframe()

            # Ensure date column is datetime
            if "date" in df.columns:
                df["date"] = pd.to_datetime(df["date"])

            return df

        except Exception as e:
            print(f"❌ Error getting prices for {ticker}: {e}")
            # Fallback to yfinance
            if self.price_provider != "yfinance":
                print("   Trying yfinance fallback...")
                result = obb.equity.price.historical(
                    symbol=ticker, start_date=start_date, end_date=end_date, provider="yfinance"
                )
                return result.to_dataframe()
            raise

    def get_current_price(self, ticker: str) -> dict:
        """Get latest price quote with bid/ask/volume"""
        try:
            result = obb.equity.price.quote(symbol=ticker, provider=self.price_provider)
            return result.to_dict()
        except Exception as e:
            print(f"❌ Error getting quote for {ticker}: {e}")
            # Fallback
            result = obb.equity.price.quote(symbol=ticker, provider="yfinance")
            return result.to_dict()

    # ==================== CORPORATE ACTIONS ====================

    def get_dividends(self, ticker: str, start_date: Optional[str] = None) -> pd.DataFrame:
        """
        Get dividend history.

        Returns:
            DataFrame with: ex_date, payment_date, amount, declaration_date
        """
        try:
            result = obb.equity.fundamental.dividends(
                symbol=ticker, provider=self.dividends_provider
            )
            df = result.to_dataframe()

            # Filter by date if provided
            if start_date and not df.empty:
                if "date" in df.columns:
                    df = df[df["date"] >= start_date]
                elif "ex_dividend_date" in df.columns:
                    df = df[df["ex_dividend_date"] >= start_date]

            return df

        except Exception as e:
            print(f"❌ Error getting dividends for {ticker}: {e}")
            return pd.DataFrame()

    def get_stock_splits(self, ticker: str) -> pd.DataFrame:
        """
        Get stock split history.

        Returns:
            DataFrame with: date, split_ratio (e.g., 2.0 for 2-for-1)
        """
        try:
            # Try FMP first (best for splits)
            result = obb.equity.fundamental.historical_splits(symbol=ticker, provider="fmp")
            return result.to_dataframe()

        except Exception:
            # Try yfinance fallback
            try:
                result = obb.equity.fundamental.historical_splits(
                    symbol=ticker, provider="yfinance"
                )
                return result.to_dataframe()
            except Exception:
                print(f"⚠️  Split data not available for {ticker}")
                return pd.DataFrame()

    def get_corporate_actions(self, ticker: str) -> dict:
        """
        Get ALL corporate actions: dividends, splits.

        Note: Merger/acquisition data requires separate APIs
        (Alpaca Corporate Actions API or Polygon Reference API)

        Returns:
            Dict with keys: 'dividends', 'splits'
        """
        actions = {
            "dividends": self.get_dividends(ticker),
            "splits": self.get_stock_splits(ticker),
        }

        return actions

    # ==================== OPTIONS DATA ====================

    def get_options_chains(
        self, ticker: str, expiration_date: Optional[str] = None
    ) -> pd.DataFrame:
        """
        Get options chain data.

        Args:
            ticker: Underlying stock symbol
            expiration_date: Specific expiration date 'YYYY-MM-DD' (optional)

        Returns:
            DataFrame with all options contracts
        """
        try:
            # yfinance supports options chains
            result = obb.derivatives.options.chains(symbol=ticker, provider=self.options_provider)
            df = result.to_dataframe()

            if expiration_date and not df.empty:
                # Filter by expiration if provided
                if "expiration" in df.columns:
                    df = df[df["expiration"] == expiration_date]

            return df

        except Exception as e:
            print(f"❌ Error getting options chains for {ticker}: {e}")
            return pd.DataFrame()

    def get_options_expirations(self, ticker: str) -> List[str]:
        """Get all available expiration dates for a ticker"""
        chains = self.get_options_chains(ticker)
        if not chains.empty and "expiration" in chains.columns:
            expirations = chains["expiration"].unique()
            # Convert to string and sort
            return sorted([str(exp) for exp in expirations if pd.notna(exp)])
        return []

    def get_options_by_expiration(
        self,
        ticker: str,
        expiration_date: str,
        option_type: Optional[str] = None,  # 'call' or 'put'
    ) -> pd.DataFrame:
        """
        Get options for a specific expiration date.

        Args:
            ticker: Underlying stock symbol
            expiration_date: Expiration date 'YYYY-MM-DD'
            option_type: Filter by 'call' or 'put' (optional)

        Returns:
            DataFrame with options contracts
        """
        chains = self.get_options_chains(ticker, expiration_date)

        if option_type and not chains.empty:
            if "option_type" in chains.columns:
                chains = chains[chains["option_type"].str.lower() == option_type.lower()]

        return chains

    # ==================== ETF DATA ====================

    def get_etf_holdings(self, ticker: str) -> pd.DataFrame:
        """
        Get ETF composition/holdings.

        Returns:
            DataFrame with holdings, weights, sectors
        """
        try:
            result = obb.etf.holdings(symbol=ticker, provider=self.etf_provider)
            return result.to_dataframe()

        except Exception:
            print(f"⚠️  ETF holdings not available for {ticker}")
            return pd.DataFrame()

    def get_etf_info(self, ticker: str) -> dict:
        """Get ETF metadata: expense ratio, inception date, etc."""
        try:
            result = obb.etf.info(symbol=ticker, provider=self.etf_provider)
            return result.to_dict()
        except:
            return {}

    # ==================== HELPER METHODS ====================

    def is_etf(self, ticker: str) -> bool:
        """Check if ticker is an ETF"""
        try:
            info = self.get_etf_info(ticker)
            return bool(info)
        except:
            return False

    def get_asset_type(self, ticker: str) -> str:
        """Determine if ticker is stock, ETF, etc."""
        if self.is_etf(ticker):
            return "ETF"
        return "STOCK"

    def bulk_get_prices(self, tickers: List[str], start_date: str, end_date: str) -> dict:
        """
        Get historical prices for multiple tickers.

        Returns:
            Dict mapping ticker -> DataFrame
        """
        results = {}
        for ticker in tickers:
            try:
                results[ticker] = self.get_historical_prices(ticker, start_date, end_date)
            except Exception as e:
                print(f"❌ Failed to get prices for {ticker}: {e}")
                results[ticker] = pd.DataFrame()

        return results


# ==================== POLYGON DIRECT API (For Mergers) ====================


class PolygonDirectAPI:
    """
    Direct access to Polygon API for features not in OpenBB.
    Use this for: mergers, detailed corporate actions, etc.
    """

    def __init__(self, api_key: str):
        self.api_key = api_key
        self.base_url = "https://api.polygon.io"

    def get_ticker_details(self, ticker: str) -> dict:
        """
        Get detailed ticker information including corporate actions.

        Returns company info, market cap, and related data.
        """
        import requests

        url = f"{self.base_url}/v3/reference/tickers/{ticker}"
        params = {"apiKey": self.api_key}

        response = requests.get(url, params=params)
        response.raise_for_status()

        return response.json()

    def get_related_companies(self, ticker: str) -> dict:
        """Get related companies (useful for merger/acquisition info)"""
        import requests

        url = f"{self.base_url}/v1/related-companies/{ticker}"
        params = {"apiKey": self.api_key}

        response = requests.get(url, params=params)

        if response.status_code == 200:
            return response.json()
        return {}


# ==================== USAGE EXAMPLE ====================

if __name__ == "__main__":
    # Initialize provider
    provider = MarketDataProvider()

    # Test historical prices
    print("\n" + "=" * 50)
    print("Testing Historical Prices")
    print("=" * 50)
    prices = provider.get_historical_prices("AAPL", "2024-01-01", "2024-01-10")
    print(f"✓ Got {len(prices)} price records")
    if not prices.empty:
        print(prices.head())

    # Test corporate actions
    print("\n" + "=" * 50)
    print("Testing Corporate Actions")
    print("=" * 50)
    actions = provider.get_corporate_actions("AAPL")
    print(f"✓ Dividends: {len(actions['dividends'])} records")
    print(f"✓ Splits: {len(actions['splits'])} records")

    if not actions["dividends"].empty:
        print("\nRecent dividends:")
        print(actions["dividends"].head())

    # Test options
    print("\n" + "=" * 50)
    print("Testing Options Data")
    print("=" * 50)
    expirations = provider.get_options_expirations("AAPL")
    print(f"✓ Got {len(expirations)} expiration dates")
    if expirations:
        print(f"Next few expirations: {expirations[:3]}")

        # Get options for first expiration
        first_exp = expirations[0]
        options = provider.get_options_by_expiration("AAPL", first_exp, "call")
        print(f"✓ Got {len(options)} call options for {first_exp}")

    # Test ETF
    print("\n" + "=" * 50)
    print("Testing ETF Data")
    print("=" * 50)
    etf_holdings = provider.get_etf_holdings("SPY")
    print(f"✓ SPY has {len(etf_holdings)} holdings")
    if not etf_holdings.empty:
        print(etf_holdings.head())

    print("\n" + "=" * 50)
    print("✅ All tests completed!")
    print("=" * 50)
