
import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import yfinance as yf
from datetime import datetime, timezone


# GLOBAL MARKET UNIVERSE

MARKETS = {
    "SPX": ("S&P 500", "^GSPC", "Equity"),
    "NDX": ("Nasdaq 100", "^NDX", "Equity"),
    "DJI": ("Dow Jones", "^DJI", "Equity"),
    "DAX": ("DAX", "^GDAXI", "Equity"),
    "SX5E": ("Euro Stoxx 50", "^STOXX50E", "Equity"),
    "EURUSD": ("EUR/USD", "EURUSD=X", "FX"),
    "GBPUSD": ("GBP/USD", "GBPUSD=X", "FX"),
    "USDJPY": ("USD/JPY", "JPY=X", "FX"),
    "XAU": ("Gold Futures", "GC=F", "Commodity"),
    "WTI": ("Crude Oil Futures", "CL=F", "Commodity"),
    "VIX": ("Volatility Index", "^VIX", "Volatility"),
    "US10Y": ("US 10Y Yield", "^TNX", "Rates"),
    "BTC": ("Bitcoin", "BTC-USD", "Crypto"),
}


# MARKET DATA ENGINE

@st.cache_data(ttl=300, show_spinner=False)
def load_market_snapshot():

    records = []
    histories = {}

    for code, (name, ticker, asset_class) in MARKETS.items():

        try:
            df = yf.Ticker(ticker).history(
                period="3mo",
                interval="1d",
                auto_adjust=False,
                timeout=10
            )

            df = df.dropna(subset=["Close"])

            if len(df) < 2:
                raise ValueError("Insufficient data")

            close = df["Close"]

            last = float(close.iloc[-1])
            previous = float(close.iloc[-2])

            change = last - previous
            change_pct = (
                change / previous * 100
                if previous != 0 else None
            )

            histories[code] = df

            records.append({
                "Ticker": code,
                "Instrument": name,
                "Asset Class": asset_class,
                "Last": last,
                "Change": change,
                "Change %": change_pct,
                "Date": df.index[-1].strftime("%Y-%m-%d"),
                "Status": "OK"
            })

        except Exception:

            records.append({
                "Ticker": code,
                "Instrument": name,
                "Asset Class": asset_class,
                "Last": None,
                "Change": None,
                "Change %": None,
                "Date": None,
                "Status": "Unavailable"
            })

    return (
        pd.DataFrame(records),
        histories,
        datetime.now(timezone.utc)
    )


# TERMINAL CHARTS

def market_chart(histories, code, title):

    if code not in histories:
        st.warning(f"{code}: Data unavailable")
        return

    df = histories[code]

    fig = go.Figure()

    fig.add_trace(
        go.Scatter(
            x=df.index,
            y=df["Close"],
            mode="lines",
            line=dict(
                color="#FF9900",
                width=1.3
            ),
            fill="none",
            name=code
        )
    )

    fig.update_layout(
        template="cn_terminal",
        title=dict(
            text=title,
            font=dict(
                size=12,
                color="#FF9900"
            )
        ),
        height=240,
        margin=dict(
            l=8,
            r=8,
            t=35,
            b=20
        ),
        paper_bgcolor="#080808",
        plot_bgcolor="#080808",
        showlegend=False,
        hovermode="x unified",
        font=dict(
            family="Menlo, monospace",
            size=10
        )
    )

    fig.update_xaxes(
        gridcolor="#252525",
        showgrid=True,
        tickfont=dict(size=9)
    )

    fig.update_yaxes(
        side="right",
        gridcolor="#252525",
        showgrid=True,
        rangemode="normal",
        tickfont=dict(size=9)
    )
    fig.update_yaxes(
        autorange=True,
        rangemode="normal",
        side="right",
        showgrid=True,
        gridcolor="#222222",
        zeroline=False,
        tickformat=".4f" if code == "EURUSD" else ",.2f",
        nticks=5,
        automargin=True
    )

    fig.update_xaxes(
        showgrid=True,
        gridcolor="#222222",
        zeroline=False,
        tickformat="%d %b",
        nticks=6
    )
    st.plotly_chart(
        fig,
        width="stretch",
        config={"displayModeBar": False},
        key=f"home_chart_{code}"
    , theme=None)


# TABLE FORMATTING

def change_color(value):

    if pd.isna(value):
        return "color: #888888"

    if value > 0:
        return "color: #00D084"

    if value < 0:
        return "color: #FF4545"

    return "color: #AAAAAA"


# HOME WORKSPACE

def render():

    left, right = st.columns([5, 1])

    with left:
        st.markdown("#### GLOBAL MARKET MONITOR")
        st.caption(
            "EQUITIES / FX / COMMODITIES / RATES"
        )

    with right:
        if st.button(
            "REFRESH",
            key="home_refresh",
            width="stretch"
        ):
            load_market_snapshot.clear()

    with st.spinner("Loading market data..."):
        snapshot, histories, fetched_at = (
            load_market_snapshot()
        )

    # TOP MARKET INDICATORS

    cols = st.columns(6)

    featured = [
        "SPX", "NDX", "EURUSD",
        "XAU", "VIX", "US10Y"
    ]

    for col, code in zip(cols, featured):

        row = snapshot[
            snapshot["Ticker"] == code
        ].iloc[0]

        if pd.isna(row["Last"]):

            col.metric(code, "N/A")

        else:

            decimals = 4 if code == "EURUSD" else 2
            value = f"{row['Last']:,.{decimals}f}"

            if code == "US10Y":
                value += "%"

            delta = (
                f"{row['Change %']:+.2f}%"
                if pd.notna(row["Change %"])
                else None
            )

            col.metric(code, value, delta)

    st.divider()

    # MULTI-PANEL MARKET MONITOR

    c1, c2 = st.columns(2)

    with c1:
        market_chart(
            histories, "SPX",
            "01 / EQUITY INDICES — S&P 500"
        )

    with c2:
        market_chart(
            histories, "EURUSD",
            "02 / FOREIGN EXCHANGE — EUR/USD"
        )

    c3, c4 = st.columns(2)

    with c3:
        market_chart(
            histories, "XAU",
            "03 / COMMODITIES — GOLD"
        )

    with c4:
        market_chart(
            histories, "VIX",
            "04 / VOLATILITY — VIX"
        )

    st.divider()

    # CROSS-ASSET WATCHLIST

    st.markdown("#### CROSS-ASSET WATCHLIST")

    styled = snapshot.style.format(
        {
            "Last": "{:,.4f}",
            "Change": "{:+,.4f}",
            "Change %": "{:+.2f}%"
        },
        na_rep="N/A"
    ).map(
        change_color,
        subset=["Change", "Change %"]
    )

    st.dataframe(
        styled,
        width="stretch",
        hide_index=True,
        height=490
    )

    st.caption(
        "SOURCE: YAHOO FINANCE | DAILY DATA | "
        "POTENTIALLY DELAYED"
    )

    st.caption(
        "FETCHED AT: "
        + fetched_at.strftime("%Y-%m-%d %H:%M UTC")
    )
