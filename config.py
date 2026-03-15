"""
Configuration for Stock & Crypto Market Intelligence Dashboard
─────────────────────────────────────────────────────────────
All assumptions and parameters are centralized here.
Update this file to change tickers, date ranges, or risk assumptions.
"""

START_DATE = "2023-01-01"
END_DATE = None  # None = today's date

# Risk-free rate: pulled from ^TNX (10Y Treasury) at runtime.
# This fallback is used only if the live fetch fails.
RISK_FREE_RATE_FALLBACK = 0.043

ASSETS = {
    # Magnificent 7
    "AAPL":    {"name": "Apple",            "type": "Stock",  "sector": "Technology"},
    "MSFT":    {"name": "Microsoft",        "type": "Stock",  "sector": "Technology"},
    "GOOGL":   {"name": "Alphabet",         "type": "Stock",  "sector": "Technology"},
    "AMZN":    {"name": "Amazon",           "type": "Stock",  "sector": "Consumer Cyclical"},
    "NVDA":    {"name": "NVIDIA",           "type": "Stock",  "sector": "Technology"},
    "META":    {"name": "Meta Platforms",   "type": "Stock",  "sector": "Technology"},
    "TSLA":    {"name": "Tesla",            "type": "Stock",  "sector": "Consumer Cyclical"},
    # Crypto
    "BTC-USD": {"name": "Bitcoin",          "type": "Crypto", "sector": "Cryptocurrency"},
    "ETH-USD": {"name": "Ethereum",         "type": "Crypto", "sector": "Cryptocurrency"},
    "SOL-USD": {"name": "Solana",           "type": "Crypto", "sector": "Cryptocurrency"},
    # Market Indices
    "^GSPC":   {"name": "S&P 500",          "type": "Index",  "sector": "Broad Market"},
    "^IXIC":   {"name": "NASDAQ Composite", "type": "Index",  "sector": "Technology"},
    "^NSEI":   {"name": "NIFTY 50",         "type": "Index",  "sector": "Broad Market"},
}

OUTPUT_FILE = "stock_market_data.xlsx"
