import streamlit as st
import numpy as np
import plotly.graph_objects as go
from engines.risk.portfolio_risk import historical_var
from engines.market.market_data import MARKET_UNIVERSE, get_market_data, market_statistics, get_option_expirations, get_option_chain, market_correlation

def render(S, T, r, sigma, legs):

    st.header("Market Intelligence Terminal")

    st.caption(
        "Yahoo Finance | Historical Prices | "
        "Volatility Analytics | Option Chains"
    )

    # CACHED DATA FUNCTIONS

    @st.cache_data(ttl=900)
    def cached_market_data(ticker, period):

        return get_market_data(
            ticker,
            period=period
        )

    @st.cache_data(ttl=900)
    def cached_expirations(ticker):

        return get_option_expirations(ticker)

    @st.cache_data(ttl=900)
    def cached_option_chain(ticker, expiration):

        return get_option_chain(
            ticker,
            expiration
        )

    @st.cache_data(ttl=900)
    def cached_correlation(tickers, period):

        return market_correlation(
            tickers,
            period=period
        )

    # MARKET CONFIGURATION

    st.subheader("Market Selection")

    md1, md2, md3 = st.columns(3)

    selected_asset = md1.selectbox(
        "Financial Instrument",
        list(MARKET_UNIVERSE.keys()),
        key="market_asset"
    )

    market_ticker = MARKET_UNIVERSE[
        selected_asset
    ]

    market_period = md2.selectbox(
        "Historical Period",
        ["3mo", "6mo", "1y", "2y", "5y"],
        index=3,
        key="market_period"
    )

    market_rf = md3.number_input(
        "Risk-Free Rate (%)",
        min_value=-5.0,
        max_value=20.0,
        value=3.0,
        step=0.25,
        key="market_rf"
    ) / 100

    load_market = st.checkbox(
        "Load Market Data",
        key="load_market_data"
    )

    if load_market:

        try:

            with st.spinner(
                "Downloading market data..."
            ):

                market_df = cached_market_data(
                    market_ticker,
                    market_period
                ).copy()

            # ANNUALIZATION CONVENTION

            market_days = (
                365 if market_ticker == "BTC-USD"
                else 252
            )

            for window in [20, 60]:

                market_df[
                    f"Realized Volatility {window}D"
                ] = (
                    market_df["Log Returns"]
                    .rolling(window)
                    .std()
                    * np.sqrt(market_days)
                )

            market_stats = market_statistics(
                market_df,
                risk_free_rate=market_rf,
                trading_days=market_days
            )

            st.caption(
                f"Ticker: {market_ticker} | "
                f"Last observation: "
                f"{market_df.index[-1]:%Y-%m-%d} | "
                "Source: Yahoo Finance"
            )

            # MARKET METRICS

            st.subheader("Market Overview")

            mk1, mk2, mk3, mk4 = st.columns(4)

            mk1.metric(
                "Last Price / Level",
                f"{market_stats['Last Price']:,.4f}",
                delta=(
                    f"{market_stats['Daily Return']:.2%}"
                )
            )

            mk2.metric(
                "Period Return",
                f"{market_stats['Total Return']:.2%}"
            )

            mk3.metric(
                "Annualized Volatility",
                f"{market_stats['Annualized Volatility']:.2%}"
            )

            mk4.metric(
                "Maximum Drawdown",
                f"{market_stats['Maximum Drawdown']:.2%}"
            )

            mk5, mk6, mk7, mk8 = st.columns(4)

            mk5.metric(
                "Annualized Arithmetic Return",
                f"{market_stats['Annualized Arithmetic Return']:.2%}"
            )

            mk6.metric(
                "Sharpe Ratio",
                f"{market_stats['Sharpe Ratio']:.3f}"
            )

            mk7.metric(
                "Best Daily Return",
                f"{market_stats['Best Daily Return']:.2%}"
            )

            mk8.metric(
                "Worst Daily Return",
                f"{market_stats['Worst Daily Return']:.2%}"
            )

            if market_ticker in ["^TNX", "^VIX"]:

                st.warning(
                    "These statistics describe changes "
                    "in the quoted index or yield level, "
                    "not an investable portfolio return."
                )

            # CANDLESTICK CHART

            st.subheader(
                "Historical Price & Technical Indicators"
            )

            fig_market = go.Figure()

            fig_market.add_trace(
                go.Candlestick(
                    x=market_df.index,
                    open=market_df["Open"],
                    high=market_df["High"],
                    low=market_df["Low"],
                    close=market_df["Close"],
                    name=market_ticker,
                    increasing_line_color="#00D4AA",
                    decreasing_line_color="#FF5252"
                )
            )

            for ma, color in [
                ("SMA 20", "#FF9F43"),
                ("SMA 50", "#6495ED"),
                ("SMA 200", "#C084FC")
            ]:

                fig_market.add_trace(
                    go.Scatter(
                        x=market_df.index,
                        y=market_df[ma],
                        name=ma,
                        line=dict(
                            color=color,
                            width=1.5
                        )
                    )
                )

            fig_market.update_layout(
                template="cn_terminal",
                height=600,
                xaxis_rangeslider_visible=False,
                yaxis_title="Price / Level",
                xaxis_title="Date"
            )

            st.plotly_chart(
                fig_market,
                width="stretch"
            , theme=None)

            # REALIZED VOLATILITY

            st.subheader("Realized Volatility")

            fig_realized_vol = go.Figure()

            for window, color in [
                (20, "#00D4AA"),
                (60, "#FF9F43")
            ]:

                fig_realized_vol.add_trace(
                    go.Scatter(
                        x=market_df.index,
                        y=market_df[
                            f"Realized Volatility {window}D"
                        ] * 100,
                        name=f"{window}-Day Volatility",
                        line=dict(
                            color=color,
                            width=2
                        )
                    )
                )

            fig_realized_vol.update_layout(
                template="cn_terminal",
                height=450,
                yaxis_title="Annualized Volatility (%)"
            )

            st.plotly_chart(
                fig_realized_vol,
                width="stretch"
            , theme=None)

            # DRAWDOWN ANALYSIS

            st.subheader("Drawdown Analysis")

            fig_drawdown = go.Figure(
                go.Scatter(
                    x=market_df.index,
                    y=market_df["Drawdown"] * 100,
                    fill="tozeroy",
                    line=dict(color="#FF5252"),
                    name="Drawdown"
                )
            )

            fig_drawdown.update_layout(
                template="cn_terminal",
                height=400,
                yaxis_title="Drawdown (%)"
            )

            st.plotly_chart(
                fig_drawdown,
                width="stretch"
            , theme=None)

            # RETURNS DISTRIBUTION

            st.subheader("Daily Returns Distribution")

            clean_returns = (
                market_df["Returns"]
                .replace(
                    [np.inf, -np.inf],
                    np.nan
                )
                .dropna()
            )

            fig_market_returns = go.Figure(
                go.Histogram(
                    x=clean_returns * 100,
                    nbinsx=80,
                    marker_color="#00D4AA",
                    name="Daily Returns"
                )
            )

            fig_market_returns.update_layout(
                template="cn_terminal",
                height=400,
                xaxis_title="Daily Return (%)",
                yaxis_title="Frequency"
            )

            st.plotly_chart(
                fig_market_returns,
                width="stretch"
            , theme=None)

            # HISTORICAL PORTFOLIO RISK

            st.divider()

            st.subheader(
                "Historical VaR — Real Market Data"
            )

            st.caption(
                "Historical returns are applied to the "
                "hypothetical portfolio from Strategy Builder."
            )

            hr1, hr2, hr3 = st.columns(3)

            real_confidence = hr1.selectbox(
                "Confidence Level",
                [0.95, 0.99, 0.999],
                index=1,
                format_func=lambda x: f"{x:.1%}",
                key="real_risk_confidence"
            )

            real_horizon = hr2.selectbox(
                "Risk Horizon",
                [
                    d for d in [1, 5, 10, 20]
                    if d / market_days <= T
                ],
                key="real_risk_horizon"
            )

            real_multiplier = hr3.number_input(
                "Position Multiplier",
                min_value=1,
                max_value=10000,
                value=100,
                key="real_risk_multiplier"
            )

            if st.checkbox(
                "Calculate Historical Portfolio Risk",
                key="calculate_real_var"
            ):

                try:

                    real_legs = [
                        (
                            kind,
                            strike,
                            quantity * real_multiplier
                        )
                        for kind, strike, quantity in legs
                    ]

                    real_risk = historical_var(
                        real_legs,
                        clean_returns.to_numpy(),
                        S=S,
                        T=T,
                        r=r,
                        sigma=sigma,
                        horizon_days=real_horizon,
                        confidence=real_confidence,
                        trading_days=market_days
                    )

                    real_stats = real_risk[
                        "statistics"
                    ]

                    rv1, rv2, rv3 = st.columns(3)

                    rv1.metric(
                        "Historical VaR",
                        f"€{real_stats['VaR']:,.2f}"
                    )

                    rv2.metric(
                        "Expected Shortfall",
                        f"€{real_stats['Expected Shortfall']:,.2f}"
                    )

                    rv3.metric(
                        "Probability of Loss",
                        f"{real_stats['Probability of Loss']:.2%}"
                    )

                    fig_real_risk = go.Figure(
                        go.Histogram(
                            x=real_risk["pnl"],
                            nbinsx=80,
                            marker_color="#00D4AA"
                        )
                    )

                    fig_real_risk.add_vline(
                        x=-real_stats["VaR"],
                        line_color="#FF9F43",
                        line_dash="dash",
                        annotation_text="VaR"
                    )

                    fig_real_risk.add_vline(
                        x=-real_stats["Expected Shortfall"],
                        line_color="#FF5252",
                        line_dash="dot",
                        annotation_text="Expected Shortfall"
                    )

                    fig_real_risk.update_layout(
                        template="cn_terminal",
                        height=450,
                        xaxis_title="Portfolio P&L (€)",
                        yaxis_title="Frequency"
                    )

                    st.plotly_chart(
                        fig_real_risk,
                        width="stretch"
                    , theme=None)

                    st.caption(
                        f"Historical scenarios: "
                        f"{real_stats['Observations']}"
                    )

                    if (
                        real_stats["Observations"]
                        * (1 - real_confidence) < 20
                    ):

                        st.warning(
                            "Very few tail observations. "
                            "Risk estimates are statistically "
                            "uncertain."
                        )

                except Exception as error:

                    st.error(
                        f"Historical risk unavailable: {error}"
                    )

            # MARKET DATA EXPORT

            st.download_button(
                "Export Historical Market Data",
                data=market_df.to_csv(),
                file_name=f"{market_ticker}_history.csv",
                mime="text/csv",
                key="export_market_data"
            )

        except Exception as error:

            st.error(
                f"Market data unavailable: {error}"
            )

    # OPTION CHAIN ANALYSIS

    st.divider()

    st.subheader("Real Market Option Chains")

    option_asset = st.selectbox(
        "Option Underlying",
        ["AAPL", "NVDA", "MSFT", "SPY", "QQQ"],
        key="real_option_asset"
    )

    if st.checkbox(
        "Load Option Chain",
        key="load_option_chain"
    ):

        try:

            expirations = cached_expirations(
                option_asset
            )

            selected_expiration = st.selectbox(
                "Expiration Date",
                expirations,
                key="real_option_expiration"
            )

            option_chain = cached_option_chain(
                option_asset,
                selected_expiration
            )

            st.dataframe(
                option_chain[
                    [
                        "Option Type",
                        "strike",
                        "bid",
                        "ask",
                        "Mid Price",
                        "lastPrice",
                        "volume",
                        "openInterest",
                        "Implied Volatility (%)"
                    ]
                ],
                width="stretch",
                hide_index=True
            )

            # IMPLIED VOLATILITY SMILE

            st.subheader(
                "Market Implied Volatility Smile"
            )

            fig_market_smile = go.Figure()

            for kind, color in [
                ("call", "#00D4AA"),
                ("put", "#FF9F43")
            ]:

                smile_data = option_chain[
                    (option_chain["Option Type"] == kind)
                    & (option_chain["bid"] > 0)
                    & (option_chain["ask"] >= option_chain["bid"])
                    & (option_chain["Implied Volatility (%)"] > 0.1)
                ].sort_values("strike")

                fig_market_smile.add_trace(
                    go.Scatter(
                        x=smile_data["strike"],
                        y=smile_data[
                            "Implied Volatility (%)"
                        ],
                        mode="lines+markers",
                        name=kind.upper(),
                        line=dict(color=color)
                    )
                )

            fig_market_smile.update_layout(
                template="cn_terminal",
                height=500,
                xaxis_title="Strike Price",
                yaxis_title="Implied Volatility (%)"
            )

            st.plotly_chart(
                fig_market_smile,
                width="stretch"
            , theme=None)

            st.caption(
                "Provider-reported implied volatility. "
                "Quotes may be delayed or stale."
            )

            st.download_button(
                "Export Option Chain",
                data=option_chain.to_csv(index=False),
                file_name=(
                    f"{option_asset}_"
                    f"{selected_expiration}_options.csv"
                ),
                mime="text/csv",
                key="export_real_options"
            )

        except Exception as error:

            st.warning(
                f"Option chain unavailable: {error}"
            )

    # CROSS-ASSET CORRELATION

    st.divider()

    st.subheader("Cross-Asset Correlation Matrix")

    selected_markets = st.multiselect(
        "Select Financial Markets",
        list(MARKET_UNIVERSE.keys()),
        default=[
            "S&P 500",
            "EUR/USD",
            "Gold Futures",
            "WTI Crude Oil",
            "VIX"
        ],
        key="correlation_assets"
    )

    correlation_period = st.selectbox(
        "Correlation Period",
        ["6mo", "1y", "2y", "5y"],
        index=1,
        key="correlation_period"
    )

    if st.checkbox(
        "Calculate Correlations",
        key="calculate_correlations"
    ):

        if len(selected_markets) < 2:

            st.warning(
                "Select at least two financial markets."
            )

        else:

            try:

                selected_tickers = [
                    MARKET_UNIVERSE[name]
                    for name in selected_markets
                ]

                aligned, corr = cached_correlation(
                    selected_tickers,
                    correlation_period
                )

                fig_correlation = go.Figure(
                    go.Heatmap(
                        x=corr.columns,
                        y=corr.index,
                        z=corr.to_numpy(),
                        zmin=-1,
                        zmax=1,
                        colorscale=[
                            [0, "#FF5252"],
                            [0.5, "#172331"],
                            [1, "#00D4AA"]
                        ],
                        text=corr.round(2).to_numpy(),
                        texttemplate="%{text}",
                        colorbar=dict(
                            title="Correlation"
                        )
                    )
                )

                fig_correlation.update_layout(
                    template="cn_terminal",
                    height=550
                )

                st.plotly_chart(
                    fig_correlation,
                    width="stretch"
                , theme=None)

                st.caption(
                    f"Aligned daily observations: "
                    f"{len(aligned)}"
                )

                st.download_button(
                    "Export Correlation Matrix",
                    data=corr.to_csv(),
                    file_name="market_correlations.csv",
                    mime="text/csv",
                    key="export_correlations"
                )

            except Exception as error:

                st.error(
                    f"Correlation unavailable: {error}"
                )

    st.info(
        "Research and educational terminal. "
        "Data are supplied by Yahoo Finance and "
        "may be delayed, incomplete or unavailable. "
        "Historical performance does not predict "
        "future performance."
    )

