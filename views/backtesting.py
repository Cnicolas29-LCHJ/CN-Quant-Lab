import streamlit as st
import numpy as np
import pandas as pd
import plotly.graph_objects as go
from engines.market.market_data import MARKET_UNIVERSE, get_market_data
from engines.trading.backtesting import STRATEGIES, run_backtest, compare_strategies

def render():

    st.header("Quantitative Strategy Backtesting")

    st.caption(
        "Historical Simulation | Trading Signals | "
        "Risk-Adjusted Performance | Transaction Costs"
    )

    # BACKTEST CONFIGURATION

    st.subheader("Backtest Configuration")

    bt_universe = {
        name: ticker
        for name, ticker in MARKET_UNIVERSE.items()
        if ticker not in ["^TNX", "^VIX"]
    }

    bt1, bt2, bt3 = st.columns(3)

    bt_asset = bt1.selectbox(
        "Financial Instrument",
        list(bt_universe.keys()),
        key="bt_asset"
    )

    bt_ticker = bt_universe[bt_asset]

    bt_period = bt2.selectbox(
        "Historical Period",
        ["1y", "2y", "5y", "10y"],
        index=2,
        key="bt_period"
    )

    bt_strategy = bt3.selectbox(
        "Trading Strategy",
        STRATEGIES,
        index=1,
        key="bt_strategy"
    )

    bt4, bt5, bt6 = st.columns(3)

    bt_capital = bt4.number_input(
        "Initial Capital",
        min_value=1000,
        max_value=10000000,
        value=10000,
        step=1000,
        key="bt_capital"
    )

    bt_cost = bt5.number_input(
        "Transaction Cost (bps)",
        min_value=0.0,
        max_value=100.0,
        value=10.0,
        step=1.0,
        key="bt_cost"
    ) / 10000

    bt_rf = bt6.number_input(
        "Risk-Free Rate (%)",
        min_value=-5.0,
        max_value=20.0,
        value=3.0,
        step=0.25,
        key="bt_rf"
    ) / 100

    bt_days = (
        365 if bt_ticker == "BTC-USD"
        else 252
    )

    st.caption(
        "Capital is expressed in hypothetical account "
        "currency units. FX conversion is not modeled."
    )

    # STRATEGY PARAMETERS

    st.subheader("Strategy Parameters")

    bt_parameters = {}

    bt_parameters["allow_short"] = st.checkbox(
        "Allow Short Selling",
        value=False,
        key="bt_short"
    )

    bt_parameters["max_leverage"] = st.slider(
        "Maximum Gross Exposure",
        min_value=1.0,
        max_value=3.0,
        value=1.0,
        step=0.25,
        key="bt_leverage"
    )

    if bt_strategy == "Moving Average Crossover":

        bp1, bp2 = st.columns(2)

        fast = bp1.slider(
            "Fast Moving Average",
            5, 100, 20,
            key="bt_fast"
        )

        slow = bp2.slider(
            "Slow Moving Average",
            min_value=fast + 1,
            max_value=250,
            value=max(50, fast + 1),
            key="bt_slow"
        )

        bt_parameters["fast_window"] = fast

        bt_parameters["slow_window"] = slow

        st.info(
            "Long when the fast moving average "
            "is above the slow moving average."
        )

    elif bt_strategy == "Momentum":

        bt_parameters["momentum_window"] = st.slider(
            "Momentum Lookback",
            5, 252, 20,
            key="bt_momentum"
        )

        st.info(
            "Exposure depends on the direction "
            "of historical price momentum."
        )

    elif bt_strategy == "Mean Reversion":

        bp1, bp2 = st.columns(2)

        bt_parameters["mean_window"] = bp1.slider(
            "Rolling Mean Window",
            5, 100, 20,
            key="bt_mean"
        )

        bt_parameters["entry_zscore"] = bp2.slider(
            "Entry Z-Score",
            0.5, 4.0, 2.0,
            step=0.25,
            key="bt_zscore"
        )

        st.info(
            "Enter when prices deviate sufficiently "
            "from their rolling mean. Exit when "
            "prices revert toward that mean."
        )

    elif bt_strategy == "Volatility Targeting":

        bp1, bp2 = st.columns(2)

        bt_parameters["target_volatility"] = (
            bp1.slider(
                "Target Annual Volatility (%)",
                5.0, 50.0, 15.0,
                step=1.0,
                key="bt_target_vol"
            ) / 100
        )

        bt_parameters["volatility_window"] = (
            bp2.slider(
                "Volatility Lookback",
                5, 100, 20,
                key="bt_vol_window"
            )
        )

        st.info(
            "Reduce exposure when realized volatility "
            "increases and increase exposure when "
            "realized volatility decreases, subject "
            "to the leverage limit."
        )

    else:

        st.info(
            "Maintain a constant long exposure "
            "to the underlying asset."
        )

    # CACHED HISTORICAL DATA

    @st.cache_data(ttl=900)
    def cached_backtest_prices(ticker, period):

        data = get_market_data(
            ticker,
            period=period
        )

        return data["Close"]

    # RUN BACKTEST

    if st.checkbox(
        "Run Historical Backtest",
        key="run_historical_backtest"
    ):

        try:

            with st.spinner(
                "Running quantitative backtest..."
            ):

                bt_prices = cached_backtest_prices(
                    bt_ticker,
                    bt_period
                )

                bt_result = run_backtest(
                    bt_prices,
                    strategy=bt_strategy,
                    initial_capital=bt_capital,
                    transaction_cost=bt_cost,
                    risk_free_rate=bt_rf,
                    trading_days=bt_days,
                    **bt_parameters
                )

            bt_history = bt_result["history"]

            bt_stats = bt_result[
                "strategy_statistics"
            ]

            bt_benchmark = bt_result[
                "benchmark_statistics"
            ]

            st.caption(
                f"Ticker: {bt_ticker} | "
                f"From: {bt_history.index[0]:%Y-%m-%d} | "
                f"To: {bt_history.index[-1]:%Y-%m-%d} | "
                f"Observations: {len(bt_history)}"
            )

            # PERFORMANCE METRICS

            st.divider()

            st.subheader("Strategy Performance")

            bm1, bm2, bm3, bm4 = st.columns(4)

            bm1.metric(
                "Final Capital",
                f"{bt_stats['Final Capital']:,.2f}",
                delta=(
                    f"{bt_stats['Total Return']:.2%}"
                )
            )

            bm2.metric(
                "CAGR",
                f"{bt_stats['CAGR']:.2%}"
            )

            bm3.metric(
                "Sharpe Ratio",
                f"{bt_stats['Sharpe Ratio']:.3f}"
            )

            bm4.metric(
                "Maximum Drawdown",
                f"{bt_stats['Maximum Drawdown']:.2%}"
            )

            bm5, bm6, bm7, bm8 = st.columns(4)

            bm5.metric(
                "Sortino Ratio",
                f"{bt_stats['Sortino Ratio']:.3f}"
            )

            bm6.metric(
                "Calmar Ratio",
                f"{bt_stats['Calmar Ratio']:.3f}"
            )

            bm7.metric(
                "Annualized Volatility",
                f"{bt_stats['Annualized Volatility']:.2%}"
            )

            bm8.metric(
                "Positive Trading Days",
                f"{bt_stats['Positive Days']:.2%}"
            )

            # EQUITY CURVES

            st.subheader(
                "Strategy vs Buy & Hold Benchmark"
            )

            fig_bt_equity = go.Figure()

            fig_bt_equity.add_trace(
                go.Scatter(
                    x=bt_history.index,
                    y=bt_history["Strategy Equity"],
                    name=bt_strategy,
                    line=dict(
                        color="#00D4AA",
                        width=2.5
                    )
                )
            )

            fig_bt_equity.add_trace(
                go.Scatter(
                    x=bt_history.index,
                    y=bt_history["Benchmark Equity"],
                    name="Buy & Hold",
                    line=dict(
                        color="#6495ED",
                        width=2
                    )
                )
            )

            fig_bt_equity.add_hline(
                y=bt_capital,
                line_dash="dash",
                line_color="gray",
                annotation_text="Initial Capital"
            )

            fig_bt_equity.update_layout(
                template="cn_terminal",
                height=550,
                xaxis_title="Date",
                yaxis_title="Portfolio Value"
            )

            st.plotly_chart(
                fig_bt_equity,
                width="stretch"
            , theme=None)

            # PERFORMANCE COMPARISON

            st.subheader("Performance Comparison")

            st.dataframe(
                bt_result["comparison"].round(4),
                width="stretch"
            )

            excess_return = (
                bt_stats["Total Return"]
                - bt_benchmark["Total Return"]
            )

            st.metric(
                "Return Difference vs Benchmark",
                f"{excess_return * 100:+.2f} pp"
            )

            # TRADING SIGNALS

            st.divider()

            st.subheader("Trading Signals")

            bt_position_change = (
                bt_history["Position"]
                .diff()
                .fillna(bt_history["Position"])
            )

            bt_buy = bt_history[
                bt_position_change > 1e-10
            ]

            bt_sell = bt_history[
                bt_position_change < -1e-10
            ]

            fig_bt_signals = go.Figure()

            fig_bt_signals.add_trace(
                go.Scatter(
                    x=bt_history.index,
                    y=bt_history["Price"],
                    name="Underlying Price",
                    line=dict(color="#6495ED")
                )
            )

            fig_bt_signals.add_trace(
                go.Scatter(
                    x=bt_buy.index,
                    y=bt_buy["Price"],
                    mode="markers",
                    name="Increase Exposure",
                    marker=dict(
                        color="#00D4AA",
                        size=9,
                        symbol="triangle-up"
                    )
                )
            )

            fig_bt_signals.add_trace(
                go.Scatter(
                    x=bt_sell.index,
                    y=bt_sell["Price"],
                    mode="markers",
                    name="Reduce Exposure",
                    marker=dict(
                        color="#FF5252",
                        size=9,
                        symbol="triangle-down"
                    )
                )
            )

            fig_bt_signals.update_layout(
                template="cn_terminal",
                height=500,
                yaxis_title="Underlying Price"
            )

            st.plotly_chart(
                fig_bt_signals,
                width="stretch"
            , theme=None)

            st.caption(
                "Markers identify exposure changes, "
                "not verified historical execution prices."
            )

            # PORTFOLIO EXPOSURE

            st.subheader("Dynamic Portfolio Exposure")

            fig_bt_exposure = go.Figure(
                go.Scatter(
                    x=bt_history.index,
                    y=bt_history["Position"] * 100,
                    fill="tozeroy",
                    line=dict(color="#00D4AA"),
                    name="Portfolio Exposure"
                )
            )

            fig_bt_exposure.add_hline(
                y=0,
                line_color="gray"
            )

            fig_bt_exposure.update_layout(
                template="cn_terminal",
                height=400,
                yaxis_title="Net Exposure (%)"
            )

            st.plotly_chart(
                fig_bt_exposure,
                width="stretch"
            , theme=None)

            # DRAWDOWN ANALYSIS

            st.subheader("Comparative Drawdown Analysis")

            fig_bt_drawdown = go.Figure()

            fig_bt_drawdown.add_trace(
                go.Scatter(
                    x=bt_history.index,
                    y=(
                        bt_history["Strategy Drawdown"]
                        * 100
                    ),
                    fill="tozeroy",
                    name="Strategy",
                    line=dict(color="#00D4AA")
                )
            )

            fig_bt_drawdown.add_trace(
                go.Scatter(
                    x=bt_history.index,
                    y=(
                        bt_history["Benchmark Drawdown"]
                        * 100
                    ),
                    name="Benchmark",
                    line=dict(color="#FF5252")
                )
            )

            fig_bt_drawdown.update_layout(
                template="cn_terminal",
                height=450,
                yaxis_title="Drawdown (%)"
            )

            st.plotly_chart(
                fig_bt_drawdown,
                width="stretch"
            , theme=None)

            # ROLLING SHARPE RATIO

            st.subheader("Rolling 60-Day Sharpe Ratio")

            fig_bt_sharpe = go.Figure(
                go.Scatter(
                    x=bt_history.index,
                    y=bt_history["Rolling Sharpe 60D"],
                    name="Rolling Sharpe",
                    line=dict(color="#C084FC")
                )
            )

            fig_bt_sharpe.add_hline(
                y=0,
                line_dash="dash",
                line_color="gray"
            )

            fig_bt_sharpe.add_hline(
                y=1,
                line_dash="dot",
                line_color="#00D4AA"
            )

            fig_bt_sharpe.update_layout(
                template="cn_terminal",
                height=400,
                yaxis_title="Annualized Sharpe Ratio"
            )

            st.plotly_chart(
                fig_bt_sharpe,
                width="stretch"
            , theme=None)

            # MONTHLY RETURN HEATMAP

            st.subheader("Monthly Strategy Returns")

            monthly_returns = (
                (1 + bt_history["Strategy Return"])
                .resample("ME")
                .prod()
                - 1
            )

            monthly_df = pd.DataFrame({
                "Return": monthly_returns,
                "Year": monthly_returns.index.year,
                "Month": monthly_returns.index.month
            })

            monthly_pivot = monthly_df.pivot(
                index="Year",
                columns="Month",
                values="Return"
            ).reindex(
                columns=range(1, 13)
            ) * 100

            monthly_limit = max(
                0.01,
                float(
                    np.nanmax(
                        np.abs(
                            monthly_pivot.to_numpy()
                        )
                    )
                )
            )

            fig_monthly = go.Figure(
                go.Heatmap(
                    x=[
                        "Jan", "Feb", "Mar",
                        "Apr", "May", "Jun",
                        "Jul", "Aug", "Sep",
                        "Oct", "Nov", "Dec"
                    ],
                    y=monthly_pivot.index.astype(str),
                    z=monthly_pivot.to_numpy(),
                    zmin=-monthly_limit,
                    zmax=monthly_limit,
                    colorscale=[
                        [0, "#FF5252"],
                        [0.5, "#172331"],
                        [1, "#00D4AA"]
                    ],
                    texttemplate="%{z:.1f}%",
                    colorbar=dict(
                        title="Return (%)"
                    )
                )
            )

            fig_monthly.update_layout(
                template="cn_terminal",
                height=400
            )

            st.plotly_chart(
                fig_monthly,
                width="stretch"
            , theme=None)

            st.caption(
                "First and last months may be partial."
            )

            # TRANSACTION COST ANALYSIS

            st.divider()

            st.subheader("Trading Cost Analysis")

            bc1, bc2, bc3, bc4 = st.columns(4)

            bc1.metric(
                "Total Transaction Costs",
                f"{bt_stats['Total Transaction Costs']:,.2f}"
            )

            bc2.metric(
                "Total Turnover",
                f"{bt_stats['Total Turnover']:.2f}x"
            )

            bc3.metric(
                "Rebalancing Events",
                f"{bt_stats['Rebalancing Events']}"
            )

            bc4.metric(
                "Average Gross Exposure",
                f"{bt_stats['Average Gross Exposure']:.2%}"
            )

            fig_bt_costs = go.Figure(
                go.Scatter(
                    x=bt_history.index,
                    y=bt_history["Cumulative Costs"],
                    fill="tozeroy",
                    line=dict(color="#FF9F43"),
                    name="Cumulative Costs"
                )
            )

            fig_bt_costs.update_layout(
                template="cn_terminal",
                height=400,
                yaxis_title="Cumulative Trading Costs"
            )

            st.plotly_chart(
                fig_bt_costs,
                width="stretch"
            , theme=None)

            # MULTI-STRATEGY COMPARISON

            st.divider()

            st.subheader("Multi-Strategy Comparison")

            if st.checkbox(
                "Compare All Trading Strategies",
                key="bt_compare_all"
            ):

                all_stats, all_curves = (
                    compare_strategies(
                        bt_prices,
                        initial_capital=bt_capital,
                        transaction_cost=bt_cost,
                        risk_free_rate=bt_rf,
                        trading_days=bt_days,
                        **bt_parameters
                    )
                )

                strategy_colors = [
                    "#6495ED",
                    "#00D4AA",
                    "#FF9F43",
                    "#C084FC",
                    "#FF5252"
                ]

                fig_all_strategies = go.Figure()

                for i, strategy_name in enumerate(
                    all_curves.columns
                ):

                    fig_all_strategies.add_trace(
                        go.Scatter(
                            x=all_curves.index,
                            y=all_curves[strategy_name],
                            name=strategy_name,
                            line=dict(
                                color=strategy_colors[i],
                                width=2
                            )
                        )
                    )

                fig_all_strategies.update_layout(
                    template="cn_terminal",
                    height=600,
                    yaxis_title="Portfolio Value"
                )

                st.plotly_chart(
                    fig_all_strategies,
                    width="stretch"
                , theme=None)

                ranking = all_stats.sort_values(
                    "Sharpe Ratio",
                    ascending=False
                )

                st.dataframe(
                    ranking[
                        [
                            "Final Capital",
                            "Total Return",
                            "CAGR",
                            "Annualized Volatility",
                            "Sharpe Ratio",
                            "Sortino Ratio",
                            "Maximum Drawdown",
                            "Total Transaction Costs"
                        ]
                    ].round(4),
                    width="stretch"
                )

                # RISK RETURN SCATTER PLOT

                st.subheader("Risk-Return Trade-Off")

                fig_risk_return = go.Figure()

                for i, name in enumerate(
                    all_stats.index
                ):

                    fig_risk_return.add_trace(
                        go.Scatter(
                            x=[
                                all_stats.loc[
                                    name,
                                    "Annualized Volatility"
                                ] * 100
                            ],
                            y=[
                                all_stats.loc[
                                    name,
                                    "CAGR"
                                ] * 100
                            ],
                            mode="markers+text",
                            name=name,
                            text=[name],
                            textposition="top center",
                            marker=dict(
                                size=14,
                                color=strategy_colors[i]
                            )
                        )
                    )

                fig_risk_return.update_layout(
                    template="cn_terminal",
                    height=500,
                    xaxis_title=(
                        "Annualized Volatility (%)"
                    ),
                    yaxis_title="CAGR (%)",
                    showlegend=False
                )

                st.plotly_chart(
                    fig_risk_return,
                    width="stretch"
                , theme=None)

                st.download_button(
                    "Export Strategy Comparison",
                    data=all_stats.to_csv(),
                    file_name="strategy_comparison.csv",
                    mime="text/csv",
                    key="bt_export_comparison"
                )

                st.warning(
                    "This comparison is in-sample. "
                    "The best historical strategy is "
                    "not necessarily the best future "
                    "strategy."
                )

            # MODEL VALIDATION

            st.subheader("Backtest Integrity Checks")

            lagged_signal = (
                bt_history["Signal"].shift(1)
            )

            lag_check = np.allclose(
                bt_history["Position"].iloc[1:],
                lagged_signal.iloc[1:]
            )

            cost_check = (
                bt_history["Transaction Cost"] >= 0
            ).all()

            drawdown_check = (
                bt_history["Strategy Drawdown"]
                <= 1e-10
            ).all()

            if lag_check:

                st.success(
                    "Signal lag consistency: PASSED"
                )

            else:

                st.error(
                    "Signal lag consistency: FAILED"
                )

            if cost_check:

                st.success(
                    "Transaction cost check: PASSED"
                )

            else:

                st.error(
                    "Transaction cost check: FAILED"
                )

            if drawdown_check:

                st.success(
                    "Drawdown consistency: PASSED"
                )

            else:

                st.error(
                    "Drawdown consistency: FAILED"
                )

            # EXPORT BACKTEST REPORT

            st.divider()

            st.subheader("Backtesting Report")

            st.dataframe(
                bt_history.tail(100).round(6),
                width="stretch"
            )

            be1, be2 = st.columns(2)

            be1.download_button(
                "Export Full Backtest",
                data=bt_history.to_csv(),
                file_name=(
                    f"{bt_ticker}_backtest.csv"
                ),
                mime="text/csv",
                key="bt_export_history"
            )

            be2.download_button(
                "Export Performance Report",
                data=(
                    bt_result["comparison"].to_csv()
                ),
                file_name="backtest_performance.csv",
                mime="text/csv",
                key="bt_export_performance"
            )

        except Exception as error:

            st.error(
                f"Backtest unavailable: {error}"
            )

    st.info(
        "Educational quantitative research model. "
        "Signals use historical information and "
        "positions are lagged by one observation. "
        "Execution prices, bid-ask spreads, slippage, "
        "market impact, borrow fees, FX conversion "
        "and margin requirements are not fully modeled. "
        "Futures roll mechanics are not simulated. "
        "Historical results do not guarantee "
        "future performance."
    )

