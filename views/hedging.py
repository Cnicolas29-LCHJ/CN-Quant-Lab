import streamlit as st
import pandas as pd
import plotly.graph_objects as go
from engines.trading.delta_hedging import dynamic_delta_hedging

def render(S, K, T, r, sigma, option_type):

    st.header("Dynamic Delta Hedging")

    st.caption(
        "Portfolio replication | Dynamic rebalancing | "
        "Transaction costs | Hedging error"
    )

    st.subheader("Hedging Parameters")

    h1, h2, h3, h4 = st.columns(4)

    hedge_steps = h1.selectbox(
        "Simulation Steps",
        [52, 126, 252, 504, 1008],
        index=2
    )

    hedge_frequency = h2.selectbox(
        "Rebalance Every N Steps",
        [1, 2, 5, 10, 21, 63],
        index=0
    )

    hedge_cost = h3.slider(
        "Transaction Cost (%)",
        0.0, 1.0, 0.10,
        step=0.01
    ) / 100

    hedge_seed = h4.number_input(
        "Random Seed",
        min_value=0,
        max_value=99999,
        value=42,
        step=1
    )

    df_hedge = dynamic_delta_hedging(
        S=S,
        K=K,
        T=T,
        r=r,
        sigma=sigma,
        option_type=option_type,
        n_steps=hedge_steps,
        hedge_frequency=hedge_frequency,
        transaction_cost=hedge_cost,
        seed=int(hedge_seed)
    )

    final_hedge = df_hedge.iloc[-1]

    # PORTFOLIO METRICS

    st.subheader("Portfolio Performance")

    p1, p2, p3, p4 = st.columns(4)

    p1.metric(
        "Hedged P&L",
        f"€{final_hedge['Hedged PnL']:.4f}"
    )

    p2.metric(
        "Unhedged P&L",
        f"€{final_hedge['Unhedged PnL']:.4f}"
    )

    p3.metric(
        "Transaction Costs",
        f"€{final_hedge['Transaction Costs']:.4f}"
    )

    p4.metric(
        "Total Turnover",
        f"€{final_hedge['Turnover']:.2f}"
    )

    st.divider()

    # HEDGED VS UNHEDGED PNL

    st.subheader("Hedged vs Unhedged P&L")

    fig_pnl_hedge = go.Figure()

    fig_pnl_hedge.add_trace(
        go.Scatter(
            x=df_hedge["Time"],
            y=df_hedge["Hedged PnL"],
            mode="lines",
            name="Delta Hedged",
            line=dict(
                color="#00D4AA",
                width=3
            )
        )
    )

    fig_pnl_hedge.add_trace(
        go.Scatter(
            x=df_hedge["Time"],
            y=df_hedge["Unhedged PnL"],
            mode="lines",
            name="Unhedged",
            line=dict(
                color="#FF5252",
                width=2
            )
        )
    )

    fig_pnl_hedge.add_hline(
        y=0,
        line_dash="dash",
        line_color="gray"
    )

    fig_pnl_hedge.update_layout(
        template="cn_terminal",
        xaxis_title="Time (Years)",
        yaxis_title="Portfolio P&L (€)",
        height=450,
        hovermode="x unified"
    )

    st.plotly_chart(
        fig_pnl_hedge,
        width="stretch"
    , theme=None)

    # UNDERLYING PRICE AND DELTA

    left_hedge, right_hedge = st.columns(2)

    with left_hedge:

        st.subheader("Underlying Price Evolution")

        fig_spot_hedge = go.Figure()

        fig_spot_hedge.add_trace(
            go.Scatter(
                x=df_hedge["Time"],
                y=df_hedge["Spot"],
                name="Underlying",
                line=dict(
                    color="#6495ED",
                    width=2
                )
            )
        )

        fig_spot_hedge.add_hline(
            y=K,
            line_dash="dash",
            annotation_text="Strike"
        )

        fig_spot_hedge.update_layout(
            template="cn_terminal",
            xaxis_title="Time (Years)",
            yaxis_title="Spot Price (€)",
            height=400
        )

        st.plotly_chart(
            fig_spot_hedge,
            width="stretch"
        , theme=None)

    with right_hedge:

        st.subheader("Dynamic Delta & Hedge")

        fig_delta_hedge = go.Figure()

        fig_delta_hedge.add_trace(
            go.Scatter(
                x=df_hedge["Time"],
                y=df_hedge["Option Delta"],
                name="Required Delta",
                line=dict(
                    color="#00D4AA",
                    width=2
                )
            )
        )

        fig_delta_hedge.add_trace(
            go.Scatter(
                x=df_hedge["Time"],
                y=df_hedge["Shares Held"],
                name="Actual Hedge",
                line=dict(
                    color="#FF9F43",
                    dash="dot"
                ),
                line_shape="hv"
            )
        )

        fig_delta_hedge.update_layout(
            template="cn_terminal",
            xaxis_title="Time (Years)",
            yaxis_title="Delta / Shares",
            height=400
        )

        st.plotly_chart(
            fig_delta_hedge,
            width="stretch"
        , theme=None)

    # RESIDUAL DELTA EXPOSURE

    st.subheader("Residual Delta Exposure")

    fig_residual = go.Figure()

    fig_residual.add_trace(
        go.Scatter(
            x=df_hedge["Time"],
            y=df_hedge["Net Delta"],
            fill="tozeroy",
            name="Net Delta",
            line=dict(
                color="#FF9F43",
                width=2
            )
        )
    )

    fig_residual.add_hline(
        y=0,
        line_dash="dash"
    )

    fig_residual.update_layout(
        template="cn_terminal",
        xaxis_title="Time (Years)",
        yaxis_title="Net Portfolio Delta",
        height=350
    )

    st.plotly_chart(
        fig_residual,
        width="stretch"
    , theme=None)

    # TRANSACTION COST ANALYSIS

    st.subheader("Cumulative Transaction Costs")

    fig_costs = go.Figure()

    fig_costs.add_trace(
        go.Scatter(
            x=df_hedge["Time"],
            y=df_hedge["Transaction Costs"],
            fill="tozeroy",
            line=dict(
                color="#AB82FF",
                width=2
            )
        )
    )

    fig_costs.update_layout(
        template="cn_terminal",
        xaxis_title="Time (Years)",
        yaxis_title="Cumulative Costs (€)",
        height=350
    )

    st.plotly_chart(
        fig_costs,
        width="stretch"
    , theme=None)

    # HEDGING FREQUENCY COMPARISON

    st.divider()

    st.subheader("Hedging Frequency Analysis")

    if st.button(
        "Run Frequency Comparison",
        key="run_frequency_comparison"
    ):

        frequency_results = []

        for frequency in [1, 2, 5, 10, 21, 63]:

            comparison = dynamic_delta_hedging(
                S=S,
                K=K,
                T=T,
                r=r,
                sigma=sigma,
                option_type=option_type,
                n_steps=hedge_steps,
                hedge_frequency=frequency,
                transaction_cost=hedge_cost,
                seed=int(hedge_seed)
            )

            result = comparison.iloc[-1]

            frequency_results.append({
                "Frequency": frequency,
                "Hedged PnL": result["Hedged PnL"],
                "Transaction Costs":
                    result["Transaction Costs"],
                "Absolute Hedging Error":
                    abs(result["Hedged PnL"])
            })

        df_frequency = pd.DataFrame(
            frequency_results
        )

        fig_frequency = go.Figure()

        fig_frequency.add_trace(
            go.Bar(
                x=df_frequency["Frequency"].astype(str),
                y=df_frequency["Absolute Hedging Error"],
                name="Absolute Hedging Error",
                marker_color="#00D4AA"
            )
        )

        fig_frequency.add_trace(
            go.Bar(
                x=df_frequency["Frequency"].astype(str),
                y=df_frequency["Transaction Costs"],
                name="Transaction Costs",
                marker_color="#FF9F43"
            )
        )

        fig_frequency.update_layout(
            template="cn_terminal",
            barmode="group",
            xaxis_title="Steps Between Rebalances",
            yaxis_title="Amount (€)",
            height=450
        )

        st.plotly_chart(
            fig_frequency,
            width="stretch"
        , theme=None)

        st.dataframe(
            df_frequency,
            width="stretch",
            hide_index=True
        )

    # TRANSACTION HISTORY

    st.subheader("Portfolio History")

    st.dataframe(
        df_hedge.round(6),
        width="stretch",
        hide_index=True
    )

    st.download_button(
        label="Export Hedging History — CSV",
        data=df_hedge.to_csv(index=False),
        file_name="cn_quant_lab_hedging.csv",
        mime="text/csv"
    )

    st.info(
        "Research simulation under Black-Scholes assumptions. "
        "Discrete rebalancing and transaction costs generate "
        "residual hedging errors. Single-path results do not "
        "establish the optimal hedging frequency."
    )

