"""Real-Time Stock Market Dashboard - Streamlit + Plotly + pandas + requests.
Run:  streamlit run app.py"""
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from plotly.subplots import make_subplots

from data import PERIODS, fetch_history
from indicators import bollinger, macd, rsi, sma

st.set_page_config(page_title="Stock Market Dashboard", page_icon="📈", layout="wide")


@st.cache_data(ttl=30, show_spinner=False)
def load(symbol, period):
    return fetch_history(symbol, period)


# ---------------------------------------------------------------- sidebar
st.sidebar.title("📈 Stock Dashboard")
watch_raw = st.sidebar.text_input("Watchlist (comma separated)", "AAPL, MSFT, TSLA, RELIANCE.NS, TCS.NS",
                                  help="Use Yahoo Finance tickers. Indian stocks: add .NS (NSE) or .BO (BSE).")
watchlist = list(dict.fromkeys(s.strip().upper() for s in watch_raw.split(",") if s.strip())) or ["AAPL"]
symbol = st.sidebar.selectbox("Focus symbol", watchlist)
period = st.sidebar.selectbox("Time range", list(PERIODS), index=2)
chart_type = st.sidebar.radio("Chart type", ["Candlestick", "Line"], horizontal=True)
st.sidebar.markdown("**Overlays**")
show_sma20 = st.sidebar.checkbox("SMA 20", True)
show_sma50 = st.sidebar.checkbox("SMA 50", False)
show_bb = st.sidebar.checkbox("Bollinger Bands", False)
show_vol = st.sidebar.checkbox("Volume", True)
show_rsi = st.sidebar.checkbox("RSI (14)", True)
st.sidebar.markdown("---")
auto = st.sidebar.checkbox("Auto-refresh", False)
every = st.sidebar.slider("Refresh every (seconds)", 10, 120, 30, 5, disabled=not auto)
if st.sidebar.button("🔄 Refresh now"):
    st.cache_data.clear()
st.sidebar.caption("Data: Yahoo Finance public API. Not financial advice.")


def fmt_money(v, cur):
    return f"{cur} {v:,.2f}".strip()


@st.fragment(run_every=every if auto else None)
def dashboard():
    df, meta = load(symbol, period)
    if meta.get("demo"):
        st.warning("⚠️ Could not reach the live market API (offline or invalid ticker). "
                   "Showing simulated DEMO data.")

    price, prev = meta["price"], meta["prev_close"]
    chg = price - prev
    pct = chg / prev * 100 if prev else 0
    st.title(f"{meta['name']}  ·  {symbol}")
    c1, c2, c3, c4, c5 = st.columns(5)
    c1.metric("Price", fmt_money(price, meta["currency"]), f"{chg:+.2f} ({pct:+.2f}%)")
    c2.metric("Period High", f"{df['High'].max():,.2f}")
    c3.metric("Period Low", f"{df['Low'].min():,.2f}")
    c4.metric("Avg Volume", f"{df['Volume'].mean():,.0f}")
    ret = (df["Close"].iloc[-1] / df["Close"].iloc[0] - 1) * 100
    c5.metric("Period Return", f"{ret:+.2f}%")
    st.caption(f"Last updated: {pd.Timestamp.now():%Y-%m-%d %H:%M:%S}"
               + (f" · auto-refresh every {every}s" if auto else ""))

    tab_price, tab_macd, tab_cmp, tab_watch, tab_data = st.tabs(
        ["📊 Price", "📉 MACD", "⚖️ Compare", "👀 Watchlist", "🗂 Data"])

    # ---- price chart
    with tab_price:
        rows = 1 + int(show_vol) + int(show_rsi)
        heights = [0.6] + [0.2] * (rows - 1)
        fig = make_subplots(rows=rows, cols=1, shared_xaxes=True, vertical_spacing=0.03, row_heights=heights)
        if chart_type == "Candlestick":
            fig.add_trace(go.Candlestick(x=df.index, open=df["Open"], high=df["High"], low=df["Low"],
                                         close=df["Close"], name="Price"), row=1, col=1)
        else:
            fig.add_trace(go.Scatter(x=df.index, y=df["Close"], name="Close", line=dict(width=2)), row=1, col=1)
        if show_sma20:
            fig.add_trace(go.Scatter(x=df.index, y=sma(df["Close"], 20), name="SMA 20",
                                     line=dict(width=1.2, color="orange")), row=1, col=1)
        if show_sma50:
            fig.add_trace(go.Scatter(x=df.index, y=sma(df["Close"], 50), name="SMA 50",
                                     line=dict(width=1.2, color="purple")), row=1, col=1)
        if show_bb:
            up, mid, lo = bollinger(df["Close"])
            fig.add_trace(go.Scatter(x=df.index, y=up, name="BB upper", line=dict(width=0.8, color="gray")), row=1, col=1)
            fig.add_trace(go.Scatter(x=df.index, y=lo, name="BB lower", line=dict(width=0.8, color="gray"),
                                     fill="tonexty", fillcolor="rgba(128,128,128,0.12)"), row=1, col=1)
        r = 2
        if show_vol:
            colors = ["#16a34a" if c >= o else "#dc2626" for c, o in zip(df["Close"], df["Open"])]
            fig.add_trace(go.Bar(x=df.index, y=df["Volume"], marker_color=colors, name="Volume"), row=r, col=1)
            fig.update_yaxes(title_text="Volume", row=r, col=1)
            r += 1
        if show_rsi:
            fig.add_trace(go.Scatter(x=df.index, y=rsi(df["Close"]), name="RSI", line=dict(color="#4f46e5")), row=r, col=1)
            fig.add_hline(y=70, line_dash="dot", line_color="red", row=r, col=1)
            fig.add_hline(y=30, line_dash="dot", line_color="green", row=r, col=1)
            fig.update_yaxes(title_text="RSI", range=[0, 100], row=r, col=1)
        fig.update_layout(height=620 + 80 * (rows - 1), xaxis_rangeslider_visible=False,
                          margin=dict(l=10, r=10, t=30, b=10), legend=dict(orientation="h", y=1.04))
        if period.startswith(("1 Month", "3 Months", "6 Months", "1 Year", "5 Years")):
            fig.update_xaxes(rangebreaks=[dict(bounds=["sat", "mon"])])
        st.plotly_chart(fig, use_container_width=True)

        last_rsi = rsi(df["Close"]).iloc[-1]
        mood = "overbought (>70)" if last_rsi > 70 else "oversold (<30)" if last_rsi < 30 else "neutral"
        st.info(f"RSI(14) = **{last_rsi:.1f}** → {mood}. "
                f"Price is {'above' if price > sma(df['Close'], 20).iloc[-1] else 'below'} its 20-period average.")

    # ---- MACD
    with tab_macd:
        line, sig, hist = macd(df["Close"])
        f2 = make_subplots(rows=1, cols=1)
        f2.add_trace(go.Bar(x=df.index, y=hist, name="Histogram",
                            marker_color=["#16a34a" if v >= 0 else "#dc2626" for v in hist]))
        f2.add_trace(go.Scatter(x=df.index, y=line, name="MACD"))
        f2.add_trace(go.Scatter(x=df.index, y=sig, name="Signal"))
        f2.update_layout(height=450, margin=dict(l=10, r=10, t=30, b=10), legend=dict(orientation="h"))
        st.plotly_chart(f2, use_container_width=True)

    # ---- comparison (normalised to 100)
    with tab_cmp:
        f3 = go.Figure()
        for s in watchlist:
            d, m = load(s, period)
            f3.add_trace(go.Scatter(x=d.index, y=d["Close"] / d["Close"].iloc[0] * 100,
                                    name=s + (" (demo)" if m.get("demo") else "")))
        f3.update_layout(height=480, yaxis_title="Indexed to 100", margin=dict(l=10, r=10, t=30, b=10),
                         legend=dict(orientation="h"))
        st.plotly_chart(f3, use_container_width=True)

    # ---- watchlist table
    with tab_watch:
        rows_ = []
        for s in watchlist:
            d, m = load(s, period)
            ch = m["price"] - m["prev_close"]
            rows_.append({"Symbol": s, "Name": m["name"], "Price": round(m["price"], 2), "Currency": m["currency"],
                          "Change": round(ch, 2),
                          "Change %": round(ch / m["prev_close"] * 100, 2) if m["prev_close"] else 0,
                          "RSI(14)": round(rsi(d["Close"]).iloc[-1], 1),
                          "Source": "demo" if m.get("demo") else "live"})
        wt = pd.DataFrame(rows_)
        st.dataframe(wt.style.map(lambda v: "color:#16a34a" if isinstance(v, (int, float)) and v > 0 else
                                  "color:#dc2626" if isinstance(v, (int, float)) and v < 0 else "",
                                  subset=["Change", "Change %"]),
                     use_container_width=True, hide_index=True)

    # ---- raw data
    with tab_data:
        st.dataframe(df.round(2).sort_index(ascending=False), use_container_width=True)
        st.download_button("⬇ Download CSV", df.to_csv().encode(), file_name=f"{symbol}_{period.split()[0]}.csv",
                           mime="text/csv")


dashboard()
