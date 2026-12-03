import streamlit as st
import numpy as np
import pandas as pd
import plotly.graph_objects as go
from engines.pricing.black_scholes import black_scholes
from engines.trading.option_strategies import build_strategy, analyze_strategy

def render(S, T, r, sigma):

    st.header("Options Strategy Builder")

    st.caption(
        "Multi-leg derivatives | Structured payoffs | "
        "Portfolio Greeks | Risk-reward analysis"
    )

    strategy_names = [
        "Long Call",
        "Long Put",
        "Bull Call Spread",
        "Bear Put Spread",
        "Long Straddle",
        "Long Strangle",
        "Long Butterfly",
        "Iron Condor",
        "Covered Call",
        "Protective Put",
        "Collar",
        "Bullish Risk Reversal",
        "Bearish Risk Reversal",
        "Short Straddle",
        "Short Strangle",
        "Custom Strategy"
    ]

    descriptions = {
        "Long Call": "Bullish directional exposure.",
        "Long Put": "Bearish directional exposure.",
        "Bull Call Spread": "Moderately bullish outlook.",
        "Bear Put Spread": "Moderately bearish outlook.",
        "Long Straddle": "Long volatility at the ATM strike.",
        "Long Strangle": "Long volatility using OTM options.",
        "Long Butterfly": "Limited-risk range strategy.",
        "Iron Condor": "Short volatility with limited risk.",
        "Covered Call": "Equity exposure with premium income.",
        "Protective Put": "Equity downside protection.",
        "Collar": "Downside protection with capped upside.",
        "Bullish Risk Reversal": "Long call and short put.",
        "Bearish Risk Reversal": "Long put and short call.",
        "Short Straddle": "Short ATM volatility.",
        "Short Strangle": "Short OTM volatility.",
        "Custom Strategy": "Build your own derivatives portfolio."
    }

    st.subheader("Strategy Configuration")

    s1, s2, s3 = st.columns(3)

    selected_strategy = s1.selectbox(
        "Select Strategy",
        strategy_names,
        index=2
    )

    strike_width = s2.slider(
        "Strike Distance (%)",
        1.0, 40.0, 10.0,
        step=1.0
    ) / 100

    contract_multiplier = s3.selectbox(
        "Contract Multiplier",
        [1, 10, 100, 1000],
        index=0
    )

    st.info(descriptions[selected_strategy])

    # CUSTOM STRATEGY

    if selected_strategy == "Custom Strategy":

        n_legs = st.number_input(
            "Number of Legs",
            min_value=1,
            max_value=10,
            value=2,
            step=1
        )

        legs = []

        for i in range(int(n_legs)):

            st.markdown(f"**Leg {i+1}**")

            l1, l2, l3, l4 = st.columns(4)

            instrument = l1.selectbox(
                "Instrument",
                ["call", "put", "stock"],
                key=f"instrument_{i}"
            )

            direction = l2.selectbox(
                "Position",
                ["Long", "Short"],
                key=f"direction_{i}"
            )

            strike = l3.number_input(
                "Strike (€)",
                min_value=0.01,
                value=float(S),
                step=1.0,
                disabled=(instrument == "stock"),
                key=f"strike_{i}"
            )

            quantity = l4.number_input(
                "Quantity",
                min_value=1,
                max_value=100,
                value=1,
                step=1,
                key=f"quantity_{i}"
            )

            signed_quantity = (
                quantity if direction == "Long"
                else -quantity
            )

            legs.append((
                instrument,
                strike,
                signed_quantity
            ))

    else:

        legs = build_strategy(
            selected_strategy,
            S,
            strike_width
        )

    # APPLY CONTRACT MULTIPLIER

    legs = [
        (kind, strike, qty * contract_multiplier)
        for kind, strike, qty in legs
    ]

    st.session_state["cn_strategy_legs"] = list(legs)

    # STRATEGY ANALYSIS

    strategy_result = analyze_strategy(
        legs,
        S=S,
        T=T,
        r=r,
        sigma=sigma
    )

    df_strategy = strategy_result["payoff"]

    df_strategy_legs = strategy_result["legs"]

    strategy_greeks = strategy_result["greeks"]

    def format_strategy_amount(value):

        if np.isposinf(value):
            return "Unlimited"

        return f"€{value:,.2f}"

    # STRATEGY METRICS

    st.subheader("Risk & Reward Metrics")

    m1, m2, m3, m4 = st.columns(4)

    net_cost = strategy_result["initial_cost"]

    m1.metric(
        "Net Debit / Credit",
        f"€{abs(net_cost):,.2f}",
        delta="Debit" if net_cost > 0 else
              "Credit" if net_cost < 0 else "Zero",
        delta_color="off"
    )

    m2.metric(
        "Maximum P&L",
        format_strategy_amount(
            strategy_result["max_profit"]
        )
    )

    m3.metric(
        "Maximum Loss",
        format_strategy_amount(
            strategy_result["max_loss"]
        )
    )

    break_evens = strategy_result["break_evens"]

    m4.metric(
        "Break-even Points",
        len(break_evens)
    )

    if break_evens:

        st.write(
            "Break-even levels: " +
            " | ".join(
                f"€{x:.2f}" for x in break_evens
            )
        )

    st.divider()

    # PAYOFF AND PNL CHART

    st.subheader("Strategy Payoff & P&L")

    fig_strategy = go.Figure()

    fig_strategy.add_trace(
        go.Scatter(
            x=df_strategy["Spot"],
            y=df_strategy["PnL"].clip(lower=0),
            fill="tozeroy",
            mode="lines",
            line=dict(width=0),
            fillcolor="rgba(0,212,170,0.18)",
            name="Profit Zone",
            hoverinfo="skip"
        )
    )

    fig_strategy.add_trace(
        go.Scatter(
            x=df_strategy["Spot"],
            y=df_strategy["PnL"].clip(upper=0),
            fill="tozeroy",
            mode="lines",
            line=dict(width=0),
            fillcolor="rgba(255,82,82,0.18)",
            name="Loss Zone",
            hoverinfo="skip"
        )
    )

    fig_strategy.add_trace(
        go.Scatter(
            x=df_strategy["Spot"],
            y=df_strategy["PnL"],
            mode="lines",
            name="Strategy P&L",
            line=dict(
                color="#00D4AA",
                width=3
            )
        )
    )

    fig_strategy.add_trace(
        go.Scatter(
            x=df_strategy["Spot"],
            y=df_strategy["Payoff"],
            mode="lines",
            name="Gross Payoff",
            line=dict(
                color="#6495ED",
                dash="dot",
                width=2
            )
        )
    )

    fig_strategy.add_hline(
        y=0,
        line_dash="dash",
        line_color="gray"
    )

    fig_strategy.add_vline(
        x=S,
        line_dash="dot",
        annotation_text="Current Spot"
    )

    for be in break_evens:

        fig_strategy.add_vline(
            x=be,
            line_dash="dash",
            line_color="#FF9F43",
            annotation_text=f"BE €{be:.2f}"
        )

    fig_strategy.update_layout(
        template="cn_terminal",
        xaxis_title="Underlying Price at Expiry (€)",
        yaxis_title="Strategy P&L (€)",
        height=550,
        hovermode="x unified"
    )

    st.plotly_chart(
        fig_strategy,
        width="stretch"
    , theme=None)

    # AGGREGATE GREEKS

    st.subheader("Aggregate Portfolio Greeks")

    greek_columns = st.columns(5)

    for column, greek in zip(
        greek_columns,
        ["Delta", "Gamma", "Vega", "Theta", "Rho"]
    ):

        column.metric(
            greek,
            f"{strategy_greeks[greek]:,.4f}"
        )

    # INDIVIDUAL LEG CONTRIBUTIONS

    st.subheader("Individual Leg Contributions")

    fig_legs = go.Figure()

    for i, (kind, strike, qty) in enumerate(legs):

        spot_grid = df_strategy["Spot"].to_numpy()

        if kind == "call":

            leg_price = black_scholes(
                S, strike, T, r, sigma, "call"
            )

            leg_pnl = qty * (
                np.maximum(spot_grid - strike, 0)
                - leg_price
            )

        elif kind == "put":

            leg_price = black_scholes(
                S, strike, T, r, sigma, "put"
            )

            leg_pnl = qty * (
                np.maximum(strike - spot_grid, 0)
                - leg_price
            )

        else:

            leg_pnl = qty * (spot_grid - S)

        direction = "Long" if qty > 0 else "Short"

        fig_legs.add_trace(
            go.Scatter(
                x=spot_grid,
                y=leg_pnl,
                name=(
                    f"Leg {i+1}: {direction} "
                    f"{kind.upper()} "
                    f"x{abs(qty)}"
                ),
                line=dict(width=2, dash="dot")
            )
        )

    fig_legs.add_trace(
        go.Scatter(
            x=df_strategy["Spot"],
            y=df_strategy["PnL"],
            name="Total Strategy",
            line=dict(
                color="#00D4AA",
                width=4
            )
        )
    )

    fig_legs.update_layout(
        template="cn_terminal",
        xaxis_title="Underlying Price at Expiry (€)",
        yaxis_title="P&L Contribution (€)",
        height=500,
        hovermode="x unified"
    )

    st.plotly_chart(
        fig_legs,
        width="stretch"
    , theme=None)

    # SPOT SCENARIO ANALYSIS

    st.subheader("Terminal Spot Scenario Analysis")

    scenario_results = []

    for shock in [
        -0.30, -0.20, -0.10,
        -0.05, 0.0, 0.05,
        0.10, 0.20, 0.30
    ]:

        shocked_spot = S * (1 + shock)

        terminal_value = 0.0

        for kind, strike, qty in legs:

            if kind == "stock":

                terminal_value += qty * shocked_spot

            elif kind == "call":

                terminal_value += qty * max(
                    shocked_spot - strike, 0
                )

            else:

                terminal_value += qty * max(
                    strike - shocked_spot, 0
                )

        scenario_pnl = terminal_value - net_cost

        scenario_results.append({
            "Spot Shock (%)": shock * 100,
            "Terminal Spot": shocked_spot,
            "Terminal PnL": scenario_pnl
        })

    df_scenarios = pd.DataFrame(
        scenario_results
    )

    fig_scenarios = go.Figure(
        go.Bar(
            x=df_scenarios["Spot Shock (%)"],
            y=df_scenarios["Terminal PnL"],
            marker_color=[
                "#00D4AA" if x >= 0 else "#FF5252"
                for x in df_scenarios["Terminal PnL"]
            ]
        )
    )

    fig_scenarios.update_layout(
        template="cn_terminal",
        xaxis_title="Terminal Spot Shock (%)",
        yaxis_title="Terminal P&L (€)",
        height=400
    )

    st.plotly_chart(
        fig_scenarios,
        width="stretch"
    , theme=None)

    # PORTFOLIO POSITIONS

    st.subheader("Portfolio Position Breakdown")

    st.dataframe(
        df_strategy_legs.round(6),
        width="stretch",
        hide_index=True
    )

    e1, e2 = st.columns(2)

    e1.download_button(
        label="Export Strategy Positions",
        data=df_strategy_legs.to_csv(index=False),
        file_name="cn_quant_lab_strategy_legs.csv",
        mime="text/csv"
    )

    e2.download_button(
        label="Export Strategy Payoff",
        data=df_strategy.to_csv(index=False),
        file_name="cn_quant_lab_strategy_payoff.csv",
        mime="text/csv"
    )

    st.info(
        "European options priced under Black-Scholes. "
        "Common volatility across strikes. "
        "Terminal P&L excludes financing, dividends "
        "and transaction costs. "
        "Greeks represent local model sensitivities."
    )

