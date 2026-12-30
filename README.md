# 📈 Real-Time Stock Market Dashboard

Interactive dashboard that tracks and visualizes live stock data.
Built with **Python, Streamlit, Plotly, pandas and Requests**. No API key needed (uses Yahoo Finance's public chart endpoint).

## Features
- Live price, change %, period high/low, average volume, period return
- Candlestick or line chart with SMA 20/50, Bollinger Bands, Volume and RSI(14)
- MACD tab, multi-stock comparison (indexed to 100), watchlist table, raw data + CSV download
- Optional auto-refresh (10-120 s)
- Works for US stocks (`AAPL`) and Indian stocks (`RELIANCE.NS`, `TCS.NS`, `.BO` for BSE)
- If you're offline, it automatically falls back to clearly-labelled **simulated demo data**, so it always runs

## Quick start
```bash
pip install -r requirements.txt
streamlit run app.py
```
The dashboard opens at **http://localhost:8501**.

## Project structure
```
app.py          Streamlit UI and charts
data.py         Data fetching (Requests) + offline demo fallback
indicators.py   SMA, EMA, RSI, MACD, Bollinger Bands (pure pandas)
```

> Data is for educational purposes only and is not financial advice.
