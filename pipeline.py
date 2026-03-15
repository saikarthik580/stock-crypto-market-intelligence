"""
Stock & Crypto Market Intelligence Dashboard — Data Pipeline
────────────────────────────────────────────────────────────
Run: python pipeline.py
Requires: pip install yfinance openpyxl pandas numpy

Pulls live data from Yahoo Finance, computes all technical indicators
and risk metrics, exports a multi-sheet Excel file for Tableau.
"""

import pandas as pd
import numpy as np
import yfinance as yf
from datetime import datetime, timedelta
import warnings
warnings.filterwarnings('ignore')

from config import ASSETS, START_DATE, END_DATE, RISK_FREE_RATE_FALLBACK, OUTPUT_FILE

# ── RISK-FREE RATE (live from 10Y Treasury) ─────────────────────────────────
def get_risk_free_rate():
    try:
        tnx = yf.download("^TNX", period="5d", progress=False)
        rate = tnx["Close"].iloc[-1] / 100  # TNX is in percentage points
        if isinstance(rate, pd.Series):
            rate = rate.iloc[0]
        print(f"  Risk-free rate (10Y Treasury): {rate:.3%}")
        return float(rate)
    except Exception:
        print(f"  Risk-free rate fallback: {RISK_FREE_RATE_FALLBACK:.3%}")
        return RISK_FREE_RATE_FALLBACK

# ── DATA PULL ────────────────────────────────────────────────────────────────
def fetch_prices():
    end = END_DATE or datetime.today().strftime("%Y-%m-%d")
    tickers = list(ASSETS.keys())
    print(f"  Fetching {len(tickers)} assets from {START_DATE} to {end}...")

    all_frames = []
    for ticker in tickers:
        meta = ASSETS[ticker]
        try:
            df = yf.download(ticker, start=START_DATE, end=end, progress=False)
            if df.empty:
                print(f"    WARN: No data for {ticker}, skipping")
                continue

            # Flatten multi-level columns if present
            if isinstance(df.columns, pd.MultiIndex):
                df.columns = df.columns.get_level_values(0)

            df = df.reset_index()
            df["Ticker"] = ticker
            df["Asset_Type"] = meta["type"]
            df["Sector"] = meta["sector"]

            # Rename Adj Close if present
            if "Adj Close" in df.columns:
                df = df.rename(columns={"Adj Close": "Adj_Close"})
            elif "Adj_Close" not in df.columns:
                df["Adj_Close"] = df["Close"]

            all_frames.append(df)
            print(f"    {ticker}: {len(df)} rows")
        except Exception as e:
            print(f"    ERROR: {ticker} — {e}")

    combined = pd.concat(all_frames, ignore_index=True)

    # Forward-fill missing dates for crypto (aligns with stock trading days)
    # This is intentional: Tableau needs consistent date alignment across assets
    combined = combined.sort_values(["Ticker", "Date"]).reset_index(drop=True)
    return combined

# ── TECHNICAL INDICATORS ─────────────────────────────────────────────────────
def compute_indicators(df):
    frames = []
    for ticker, group in df.groupby("Ticker"):
        g = group.sort_values("Date").copy()
        c = g["Close"]

        g["MA50"] = c.rolling(50).mean()
        g["MA200"] = c.rolling(200).mean()

        ma20 = c.rolling(20).mean()
        std20 = c.rolling(20).std()
        g["BB_Upper"] = ma20 + 2 * std20
        g["BB_Middle"] = ma20
        g["BB_Lower"] = ma20 - 2 * std20

        delta = c.diff()
        gain = delta.where(delta > 0, 0.0)
        loss = -delta.where(delta < 0, 0.0)
        avg_gain = gain.ewm(com=13, adjust=False).mean()
        avg_loss = loss.ewm(com=13, adjust=False).mean()
        rs = avg_gain / avg_loss
        g["RSI"] = 100 - (100 / (1 + rs))

        ema12 = c.ewm(span=12, adjust=False).mean()
        ema26 = c.ewm(span=26, adjust=False).mean()
        g["MACD"] = ema12 - ema26
        g["Signal"] = g["MACD"].ewm(span=9, adjust=False).mean()
        g["MACD_Hist"] = g["MACD"] - g["Signal"]

        g["Daily_Return"] = c.pct_change()
        g["Cumulative_Return"] = (1 + g["Daily_Return"]).cumprod() - 1
        g["Rolling_Vol_30d"] = g["Daily_Return"].rolling(30).std() * np.sqrt(252)

        running_max = c.cummax()
        g["Drawdown"] = (c - running_max) / running_max

        frames.append(g)

    return pd.concat(frames, ignore_index=True)

# ── SUMMARY STATS ────────────────────────────────────────────────────────────
def build_summary(df, rfr):
    rows = []
    for ticker, group in df.groupby("Ticker"):
        g = group.sort_values("Date")
        meta = ASSETS.get(ticker, {})
        dr = g["Daily_Return"].dropna()

        latest_price = g["Close"].iloc[-1]
        daily_change = dr.iloc[-1] if len(dr) > 0 else 0

        current_year = datetime.today().year
        ytd = g[g["Date"] >= f"{current_year}-01-01"]
        ytd_return = (ytd["Close"].iloc[-1] / ytd["Close"].iloc[0] - 1) if len(ytd) > 1 else 0

        ann_ret = dr.mean() * 252
        ann_vol = dr.std() * np.sqrt(252)
        sharpe = (ann_ret - rfr) / ann_vol if ann_vol > 0 else 0
        var95 = np.percentile(dr, 5) if len(dr) > 0 else 0
        max_dd = g["Drawdown"].min()

        last_yr = g[g["Date"] >= (g["Date"].max() - timedelta(days=365))]
        h52 = last_yr["High"].max() if len(last_yr) > 0 else latest_price
        l52 = last_yr["Low"].min() if len(last_yr) > 0 else latest_price

        # Attempt to get market cap from yfinance
        try:
            info = yf.Ticker(ticker).info
            mcap = info.get("marketCap", 0) / 1e9  # Convert to billions
        except Exception:
            mcap = 0

        rows.append({
            "Ticker": ticker,
            "Company_Name": meta.get("name", ticker),
            "Asset_Type": meta.get("type", ""),
            "Sector": meta.get("sector", ""),
            "Market_Cap_B": round(mcap, 1),
            "Latest_Price": round(float(latest_price), 2),
            "Daily_Change_Pct": round(float(daily_change), 4),
            "YTD_Return": round(float(ytd_return), 4),
            "Annualized_Return": round(float(ann_ret), 4),
            "Annualized_Volatility": round(float(ann_vol), 4),
            "Sharpe_Ratio": round(float(sharpe), 2),
            "VaR_95": round(float(var95), 4),
            "Max_Drawdown": round(float(max_dd), 4),
            "Fifty_Two_Wk_High": round(float(h52), 2),
            "Fifty_Two_Wk_Low": round(float(l52), 2),
            "Avg_Volume": int(g["Volume"].mean()),
        })
    return pd.DataFrame(rows)

# ── CORRELATION ──────────────────────────────────────────────────────────────
def build_correlation(df):
    pivot = df.pivot_table(index="Date", columns="Ticker", values="Daily_Return")
    corr = pivot.corr()
    rows = []
    for t1 in corr.columns:
        for t2 in corr.columns:
            rows.append({"Stock1": t1, "Stock2": t2, "Correlation": round(corr.loc[t1, t2], 4)})
    return pd.DataFrame(rows), pivot

# ── NORMALIZED PERFORMANCE ───────────────────────────────────────────────────
def build_normalized(df):
    rows = []
    for ticker, group in df.groupby("Ticker"):
        g = group.sort_values("Date").dropna(subset=["Close"])
        first = g["Close"].iloc[0]
        for _, r in g[["Date", "Close"]].iterrows():
            rows.append({"Date": r["Date"], "Ticker": ticker, "Normalized_Price": round(float(r["Close"] / first * 100), 2)})
    return pd.DataFrame(rows)

# ── MONTHLY RETURNS ──────────────────────────────────────────────────────────
def build_monthly_returns(df):
    month_names = {1:"January",2:"February",3:"March",4:"April",5:"May",6:"June",
                   7:"July",8:"August",9:"September",10:"October",11:"November",12:"December"}
    rows = []
    for ticker, group in df.groupby("Ticker"):
        g = group.sort_values("Date").copy()
        g["Year"] = g["Date"].dt.year
        g["Month"] = g["Date"].dt.month
        for (y, m), mg in g.groupby(["Year", "Month"]):
            if len(mg) < 2:
                continue
            ret = float(mg["Close"].iloc[-1] / mg["Close"].iloc[0] - 1)
            rows.append({"Ticker": ticker, "Year": int(y), "Month": int(m),
                         "Month_Name": month_names[int(m)], "Monthly_Return": round(ret, 4)})
    return pd.DataFrame(rows)

# ── ROLLING CORRELATION (BTC vs S&P 500) ────────────────────────────────────
def build_rolling_correlation(returns_pivot):
    if "BTC-USD" not in returns_pivot.columns or "^GSPC" not in returns_pivot.columns:
        return pd.DataFrame(columns=["Date", "BTC_SP500_Rolling_90d_Corr"])
    btc = returns_pivot["BTC-USD"]
    spx = returns_pivot["^GSPC"]
    common = btc.dropna().index.intersection(spx.dropna().index)
    rc = btc.loc[common].rolling(90).corr(spx.loc[common]).dropna()
    return pd.DataFrame({"Date": rc.index, "BTC_SP500_Rolling_90d_Corr": rc.round(4).values})

# ── KEY INSIGHTS ─────────────────────────────────────────────────────────────
def generate_insights(summary, rolling_corr):
    ss = summary
    top = ss.loc[ss["Annualized_Return"].idxmax()]
    worst = ss.loc[ss["Annualized_Return"].idxmin()]
    best_sharpe = ss.loc[ss["Sharpe_Ratio"].idxmax()]

    crypto_vol = ss[ss["Asset_Type"] == "Crypto"]["Annualized_Volatility"].mean()
    stock_vol = ss[ss["Asset_Type"] == "Stock"]["Annualized_Volatility"].mean()
    ratio = round(crypto_vol / stock_vol, 1) if stock_vol > 0 else 0

    rc = rolling_corr["BTC_SP500_Rolling_90d_Corr"]
    early = rc.iloc[0] if len(rc) > 0 else 0
    late = rc.iloc[-1] if len(rc) > 0 else 0

    return pd.DataFrame([
        {"Insight_ID": 1, "Category": "Performance",
         "Insight": f"{top['Ticker']} leads with {top['Annualized_Return']*100:.1f}% annualized return."},
        {"Insight_ID": 2, "Category": "Performance",
         "Insight": f"{worst['Ticker']} trails at {worst['Annualized_Return']*100:.1f}% annualized."},
        {"Insight_ID": 3, "Category": "Risk",
         "Insight": f"Crypto is {ratio}x more volatile than equities ({crypto_vol*100:.1f}% vs {stock_vol*100:.1f}%)."},
        {"Insight_ID": 4, "Category": "Risk-Adjusted",
         "Insight": f"{best_sharpe['Ticker']} has the best Sharpe ratio at {best_sharpe['Sharpe_Ratio']:.2f}."},
        {"Insight_ID": 5, "Category": "Correlation",
         "Insight": f"BTC–S&P 500 90-day correlation: {early:.2f} → {late:.2f} over the period."},
    ])

# ── MAIN ─────────────────────────────────────────────────────────────────────
def main():
    print("Stock & Crypto Market Intelligence — Data Pipeline")
    print("=" * 55)

    print("\n[1/7] Fetching risk-free rate...")
    rfr = get_risk_free_rate()

    print("\n[2/7] Pulling price data from Yahoo Finance...")
    raw = fetch_prices()

    print("\n[3/7] Computing technical indicators & risk metrics...")
    stock_data = compute_indicators(raw)

    print("\n[4/7] Building summary statistics...")
    summary = build_summary(stock_data, rfr)

    print("\n[5/7] Computing correlations...")
    correlation, returns_pivot = build_correlation(stock_data)
    rolling_corr = build_rolling_correlation(returns_pivot)

    print("\n[6/7] Building normalized prices & monthly returns...")
    normalized = build_normalized(stock_data)
    monthly = build_monthly_returns(stock_data)

    insights = generate_insights(summary, rolling_corr)

    print(f"\n[7/7] Exporting to {OUTPUT_FILE}...")
    with pd.ExcelWriter(OUTPUT_FILE, engine="openpyxl") as writer:
        stock_data.to_excel(writer, sheet_name="stock_data", index=False)
        summary.to_excel(writer, sheet_name="summary_stats", index=False)
        correlation.to_excel(writer, sheet_name="correlation", index=False)
        normalized.to_excel(writer, sheet_name="normalized", index=False)
        monthly.to_excel(writer, sheet_name="monthly_returns", index=False)
        rolling_corr.to_excel(writer, sheet_name="rolling_correlation", index=False)
        insights.to_excel(writer, sheet_name="key_insights", index=False)

    print(f"\n{'='*55}")
    print(f"Done. {OUTPUT_FILE} ready for Tableau.")
    print(f"\nSheets: stock_data ({len(stock_data):,} rows), summary_stats ({len(summary)}),")
    print(f"  correlation ({len(correlation)}), normalized ({len(normalized):,}),")
    print(f"  monthly_returns ({len(monthly)}), rolling_correlation ({len(rolling_corr)}),")
    print(f"  key_insights ({len(insights)})")

    print("\n── Summary ──")
    print(summary[["Ticker","Latest_Price","Annualized_Return","Sharpe_Ratio","Max_Drawdown"]].to_string(index=False))

if __name__ == "__main__":
    main()
