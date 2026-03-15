# Stock & Crypto Market Intelligence Dashboard

A 4-page interactive financial analytics dashboard covering the Magnificent 7 stocks, major cryptocurrencies, and global market indices. Built with Python for data engineering and Tableau Public for visualization.

**[Live Dashboard →](https://public.tableau.com/app/profile/sai.karthik.nimmagadda/viz/StockCryptoMarketIntelligenceDashboard/Page1_Market_Pulse)**

## Architecture

```
Yahoo Finance (yfinance)
       ↓
Python (Pandas, NumPy)
  • 3 years of daily OHLCV data (13 assets)
  • Technical indicators: MA50, MA200, RSI, MACD, Bollinger Bands
  • Risk metrics: Sharpe Ratio, VaR 95%, Max Drawdown, Rolling Volatility
  • Correlation matrices, normalized performance, monthly returns
       ↓
7 CSV files (analysis-ready, one per data domain)
       ↓
Tableau Public (4 interactive dashboards)
```

## Data Note

The published dashboard uses **simulated market data** that mirrors realistic price behavior — proper volatility profiles, cross-asset correlations, and accurate metric ranges. This was a deliberate choice to focus entirely on the visualization and reporting layer.

**To switch to real data**, run the included pipeline:

```bash
pip install -r requirements.txt
python pipeline.py
python convert_to_csv.py
```

This pulls live data from Yahoo Finance, computes all indicators and risk metrics, and generates the same 7 CSV files. Replace the existing CSVs, refresh Tableau, and republish — the dashboard works identically with real data.

## Dashboard Pages

**Page 1 — Market Pulse:** KPI cards for major indices and crypto, 13×13 correlation heatmap, risk-return scatter plot, normalized YTD performance comparison.

**Page 2 — Stock Deep-Dive:** Parameter-driven single-stock analysis with price chart (Bollinger Bands + Moving Averages), volume bars, RSI with overbought/oversold bands, MACD with signal line, and key stats card. All visuals update from one stock selector.

**Page 3 — Risk Analytics:** Rolling 30-day volatility across all assets, max drawdown area chart, risk vs return scatter with asset type segmentation.

**Page 4 — Crypto vs Equity:** BTC monthly returns calendar heatmap, rolling 90-day BTC–S&P 500 correlation, volatility comparison bar chart, normalized crypto vs index performance.

## Assets Tracked

**Stocks (Magnificent 7):** AAPL, MSFT, GOOGL, AMZN, NVDA, META, TSLA

**Crypto:** BTC, ETH, SOL

**Indices:** S&P 500, NASDAQ, NIFTY 50

## Pipeline

The data pipeline (`pipeline.py` + `config.py`) handles:

- Live data pull from Yahoo Finance via yfinance
- Risk-free rate fetched automatically from 10-Year Treasury (^TNX)
- Technical indicators: RSI (Wilder smoothing, 14-day), MACD (12/26/9), Bollinger Bands (20-day, 2σ), MA50, MA200
- Risk metrics: Annualized return, volatility, Sharpe ratio, VaR 95%, max drawdown, rolling 30-day volatility
- Correlation matrix (13×13) and rolling 90-day BTC vs S&P 500 correlation
- Normalized performance (base 100) and monthly returns for calendar heatmap
- Export to Excel with 7 purpose-built sheets, then CSV conversion for Tableau

## Assumptions & Limitations

- **Risk-free rate:** Pulled live from ^TNX. Fallback: 4.3% if fetch fails.
- **Data source:** Yahoo Finance via yfinance (unofficial, free). May break if Yahoo changes endpoints.
- **Crypto alignment:** Crypto trades 24/7 but stocks don't. Daily alignment uses trading days only.
- **Data refresh:** Manual. Re-run pipeline to update. Tableau Public does not support live connections.

## Tech Stack

Python 3.12, Pandas, NumPy, yfinance, Tableau Public

## Files

| File | Purpose |
|------|---------|
| `config.py` | All tickers, date ranges, parameters in one place |
| `pipeline.py` | Full data pipeline — fetch, compute, export |
| `convert_to_csv.py` | Converts Excel output to 7 CSVs for Tableau |
| `requirements.txt` | Python dependencies |
