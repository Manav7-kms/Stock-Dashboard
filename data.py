"""Market-data layer: Yahoo Finance public chart API via `requests` (no API key needed).
If the network / API is unavailable, falls back to clearly-labelled simulated demo data
so the dashboard still runs for demos and evaluation."""
import hashlib

import numpy as np
import pandas as pd
import requests

URL = "https://query1.finance.yahoo.com/v8/finance/chart/{symbol}"
HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; StockDashboard/1.0)"}

# label -> (range, interval)
PERIODS = {
    "1 Day (5m)": ("1d", "5m"),
    "5 Days (15m)": ("5d", "15m"),
    "1 Month": ("1mo", "1d"),
    "3 Months": ("3mo", "1d"),
    "6 Months": ("6mo", "1d"),
    "1 Year": ("1y", "1d"),
    "5 Years (weekly)": ("5y", "1wk"),
}


def _demo(symbol: str, rng_: str, interval: str):
    """Deterministic random-walk so charts look realistic offline."""
    seed = int(hashlib.md5(symbol.encode()).hexdigest()[:8], 16)
    rs = np.random.default_rng(seed)
    n = {"1d": 78, "5d": 130, "1mo": 22, "3mo": 64, "6mo": 126, "1y": 252, "5y": 260}.get(rng_, 100)
    freq = {"5m": "5min", "15m": "15min", "1d": "B", "1wk": "W"}.get(interval, "B")
    idx = pd.date_range(end=pd.Timestamp.now().floor("min"), periods=n, freq=freq)
    base = 50 + seed % 450
    close = base * np.exp(np.cumsum(rs.normal(0.0003, 0.012, n)))
    open_ = np.r_[close[0], close[:-1]]
    high = np.maximum(open_, close) * (1 + rs.uniform(0, 0.008, n))
    low = np.minimum(open_, close) * (1 - rs.uniform(0, 0.008, n))
    df = pd.DataFrame({"Open": open_, "High": high, "Low": low, "Close": close,
                       "Volume": rs.integers(1_000_000, 9_000_000, n)}, index=idx)
    meta = {"name": f"{symbol} (demo data)", "currency": "USD", "prev_close": float(close[0]),
            "price": float(close[-1]), "demo": True}
    return df, meta


def fetch_history(symbol: str, period_label: str):
    """Returns (DataFrame[Open,High,Low,Close,Volume], meta dict)."""
    rng_, interval = PERIODS[period_label]
    symbol = symbol.strip().upper()
    try:
        r = requests.get(URL.format(symbol=symbol), params={"range": rng_, "interval": interval},
                         headers=HEADERS, timeout=10)
        r.raise_for_status()
        res = r.json()["chart"]["result"][0]
        q = res["indicators"]["quote"][0]
        df = pd.DataFrame({"Open": q["open"], "High": q["high"], "Low": q["low"],
                           "Close": q["close"], "Volume": q["volume"]},
                          index=pd.to_datetime(res["timestamp"], unit="s", utc=True))
        df = df.dropna(subset=["Close"]).fillna({"Volume": 0})
        if df.empty:
            raise ValueError("empty data")
        try:  # show in exchange-local time when available
            tz = res["meta"].get("exchangeTimezoneName")
            df.index = df.index.tz_convert(tz) if tz else df.index
        except Exception:
            pass
        m = res["meta"]
        meta = {"name": m.get("longName") or m.get("shortName") or symbol,
                "currency": m.get("currency", ""),
                "price": float(m.get("regularMarketPrice") or df["Close"].iloc[-1]),
                "prev_close": float(m.get("chartPreviousClose") or m.get("previousClose") or df["Close"].iloc[0]),
                "demo": False}
        return df, meta
    except Exception:
        return _demo(symbol, rng_, interval)
