import streamlit as st
import yfinance as yf
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import warnings
warnings.filterwarnings('ignore')

st.set_page_config(page_title="Absolute Maximum Crypto Engine", layout="wide")
st.title("🚀 Absolute Maximum Crypto Engine")
st.caption("Residual ratings • Rankings • Charts • BTC-relative")

default = "BTC-USD,ETH-USD,SOL-USD,BNB-USD,XRP-USD,ADA-USD,AVAX-USD,DOGE-USD,DOT-USD,LINK-USD"
tickers_input = st.sidebar.text_area("Tickers", default, height=100)
lookback = st.sidebar.selectbox("Period", ["1mo", "3mo", "6mo", "1y"], index=2)
tickers = [t.strip().upper() for t in tickers_input.split(",") if t.strip()]

@st.cache_data(ttl=1800)
def load(tickers, period):
    data = {}
    for t in tickers:
        try:
            df = yf.download(t, period=period, progress=False, auto_adjust=True)
            if df is not None and not df.empty and len(df) > 20:
                data[t] = df
        except:
            continue
    return data

with st.spinner("Loading Absolute Maximum ratings..."):
    raw = load(tickers, lookback)

if not raw:
    st.error("No data. Check tickers.")
    st.stop()

def rate(ticker, df, btc_returns=None):
    close = df["Close"].squeeze()
    price = float(close.iloc[-1])
    ret30 = (price / float(close.iloc[-30]) - 1) * 100 if len(close) > 30 else 0.0
    sma20 = float(close.rolling(20).mean().iloc[-1]) if len(close) > 20 else price
    sma50 = float(close.rolling(50).mean().iloc[-1]) if len(close) > 50 else price

    delta = close.diff()
    gain = delta.clip(lower=0).rolling(14).mean()
    loss = (-delta.clip(upper=0)).rolling(14).mean()
    rsi = 100 - (100 / (1 + gain / (loss + 1e-9)))
    rsi_val = float(rsi.iloc[-1]) if pd.notna(rsi.iloc[-1]) else 50.0

    tech = 50.0
    if price > sma20: tech += 10
    if price > sma50: tech += 8
    if rsi_val < 35: tech += 8
    tech = max(0, min(100, tech))

    mom = 50.0 + max(-25, min(25, ret30 * 0.8))
    mom = max(0, min(100, mom))

    vol = close.pct_change().std() * np.sqrt(365) * 100
    physics = 50.0 + (10 if vol < 70 else 0)
    physics = max(0, min(100, physics))

    outlier = 50.0
    if ret30 < -15: outlier += 12
    outlier = max(0, min(100, outlier))

    rel = 50.0
    if btc_returns is not None and len(close) > 30:
        ret = close.pct_change().dropna()
        common = ret.index.intersection(btc_returns.index)
        if len(common) > 20:
            rel_ret = (ret.loc[common].iloc[-30:].sum() - btc_returns.loc[common].iloc[-30:].sum()) * 100
            rel = 50.0 + max(-20, min(20, rel_ret))
    rel = max(0, min(100, rel))

    absolute = tech * 0.30 + mom * 0.25 + physics * 0.20 + outlier * 0.15 + rel * 0.10
    absolute = max(0, min(100, absolute))
    conf = max(45, min(95, 100 - np.std([tech, mom, physics, outlier, rel]) * 1.1))

    return {
        "Ticker": ticker,
        "Price": round(price, 2),
        "Absolute": round(absolute, 1),
        "Confidence": round(conf, 1),
        "Tech": round(tech, 1),
        "Mom": round(mom, 1),
        "Physics": round(physics, 1),
        "Outlier": round(outlier, 1),
        "Rel": round(rel, 1),
        "30D%": round(ret30, 2),
        "RSI": round(rsi_val, 1)
    }

btc_df = raw.get("BTC-USD")
btc_returns = btc_df["Close"].squeeze().pct_change().dropna() if btc_df is not None else None

rows = [rate(t, df, btc_returns) for t, df in raw.items()]
df_rank = pd.DataFrame(rows).sort_values("Absolute", ascending=False).reset_index(drop=True)
df_rank.index += 1

st.subheader("Absolute Maximum Rankings")
st.dataframe(df_rank, use_container_width=True)

if not df_rank.empty:
    top = df_rank.iloc[0]
    st.success(f"Highest: {top['Ticker']} — {top['Absolute']} (Confidence {top['Confidence']}%)")

st.subheader("Chart")
choice = st.selectbox("Select", df_rank["Ticker"].tolist())
df = raw[choice]
fig = go.Figure()
fig.add_trace(go.Scatter(
    x=df.index, y=df["Close"].squeeze(),
    mode="lines", name="Price",
    line=dict(color="#00d4ff", width=2)
))
fig.update_layout(
    title=choice,
    template="plotly_dark",
    height=420,
    margin=dict(l=10, r=10, t=40, b=10)
)
st.plotly_chart(fig, use_container_width=True)

st.caption("Absolute Maximum Crypto Engine • Residual layers active")