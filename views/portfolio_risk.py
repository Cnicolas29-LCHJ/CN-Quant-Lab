import streamlit as st
import numpy as np
import pandas as pd
import plotly.graph_objects as go
from engines.risk.portfolio_risk import parametric_var, monte_carlo_var, historical_var, generate_synthetic_returns, risk_statistics

def render(S, K, T, r, sigma, option_type, legs):

    st.header("Portfolio Risk Management")

    st.caption(
        "Value at Risk | Expected Shortfall | "
        "Full Revaluation | Market Risk Analytics"
    )

    st.subheader("Risk Configuration")

    r1, r2, r3, r4 = st.columns(4)

    risk_confidence = r1.selectbox(
        "Confidence Level",
        [0.95, 0.99, 0.999],
        index=1,
        format_func=lambda x: f"{x:.1%}",
        key="risk_confidence"
    )

    risk_horizon = r2.selectbox(
        "Risk Horizon",
        [d for d in [1, 5, 10, 20]
         if d / 252 <= T],
        format_func=lambda x: f"{x} trading days",
        key="risk_horizon"
    )

    risk_simulations = r3.selectbox(
        "Monte Carlo Simulations",
        [10000, 50000, 100000, 250000],
        index=1
    )

    risk_seed = r4.number_input(
        "Simulation Seed",
        min_value=0,
        max_value=99999,
        value=42,
        step=1,
        key="risk_seed"
    )

    # PORTFOLIO SELECTION

    st.subheader("Portfolio Selection")

    risk_portfolio = st.radio(
        "Portfolio Source",
        [
            "Current Strategy",
            "Long Option",
            "Short Option",
            "Equity Position"
        ],
        horizontal=True
    )

    if risk_portfolio == "Current Strategy":

        risk_legs = list(legs)

    else:

        risk_quantity = st.number_input(
            "Position Size",
            min_value=1,
            max_value=100000,
            value=100,
            step=10,
            key="risk_quantity"
        )

        if risk_portfolio == "Long Option":

            risk_legs = [
                (option_type, K, risk_quantity)
            ]

        elif risk_portfolio == "Short Option":

            risk_legs = [
                (option_type, K, -risk_quantity)
            ]

        else:

            risk_legs = [
                ("stock", S, risk_quantity)
            ]

    st.session_state["cn_risk_legs"] = list(risk_legs)

    st.write("Selected portfolio positions:")

    st.dataframe(
        pd.DataFrame(
            risk_legs,
            columns=[
                "Instrument",
                "Strike / Reference",
                "Signed Quantity"
            ]
        ),
        width="stretch",
        hide_index=True
    )

    # RISK ENGINE

    synthetic_history = generate_synthetic_returns(
        n_days=2500,
        sigma=sigma,
        seed=123
    )

    param_risk = parametric_var(
        risk_legs,
        S=S,
        T=T,
        r=r,
        sigma=sigma,
        horizon_days=risk_horizon,
        confidence=risk_confidence
    )

    mc_risk = monte_carlo_var(
        risk_legs,
        S=S,
        T=T,
        r=r,
        sigma=sigma,
        horizon_days=risk_horizon,
        confidence=risk_confidence,
        n_simulations=risk_simulations,
        seed=int(risk_seed)
    )

    hist_risk = historical_var(
        risk_legs,
        synthetic_history,
        S=S,
        T=T,
        r=r,
        sigma=sigma,
        horizon_days=risk_horizon,
        confidence=risk_confidence
    )

    mc_stats = mc_risk["statistics"]

    hist_stats = hist_risk["statistics"]

    # KEY RISK INDICATORS

    st.divider()

    st.subheader("Key Risk Indicators")

    k1, k2, k3, k4 = st.columns(4)

    k1.metric(
        "Parametric VaR",
        f"€{param_risk['VaR']:,.2f}"
    )

    k2.metric(
        "Monte Carlo VaR",
        f"€{mc_stats['VaR']:,.2f}"
    )

    k3.metric(
        "Synthetic Historical VaR",
        f"€{hist_stats['VaR']:,.2f}"
    )

    k4.metric(
        "Monte Carlo Expected Shortfall",
        f"€{mc_stats['Expected Shortfall']:,.2f}"
    )

    k5, k6, k7, k8 = st.columns(4)

    k5.metric(
        "Portfolio Market Value",
        f"€{mc_risk['initial_value']:,.2f}"
    )

    k6.metric(
        "Probability of Loss",
        f"{mc_stats['Probability of Loss']:.2%}"
    )

    k7.metric(
        "Portfolio Delta",
        f"{param_risk['Portfolio Delta']:,.4f}"
    )

    k8.metric(
        "Dollar Delta",
        f"€{param_risk['Dollar Delta']:,.2f}"
    )

    # RISK DISTRIBUTION

    st.subheader("Monte Carlo P&L Distribution")

    risk_pnl = mc_risk["pnl"]

    var_threshold = -mc_stats["VaR"]

    es_threshold = -mc_stats["Expected Shortfall"]

    counts, bin_edges = np.histogram(
        risk_pnl,
        bins=100
    )

    bin_centers = (
        bin_edges[:-1] + bin_edges[1:]
    ) / 2

    bin_colors = [
        "#FF5252" if x <= var_threshold
        else "#00D4AA"
        for x in bin_centers
    ]

    fig_risk_distribution = go.Figure()

    fig_risk_distribution.add_trace(
        go.Bar(
            x=bin_centers,
            y=counts,
            width=np.diff(bin_edges),
            marker_color=bin_colors,
            name="P&L Distribution"
        )
    )

    fig_risk_distribution.add_vline(
        x=var_threshold,
        line_color="#FF9F43",
        line_dash="dash",
        annotation_text="VaR"
    )

    fig_risk_distribution.add_vline(
        x=es_threshold,
        line_color="#FF5252",
        line_dash="dot",
        annotation_text="Expected Shortfall"
    )

    fig_risk_distribution.update_layout(
        template="cn_terminal",
        xaxis_title="Portfolio P&L (€)",
        yaxis_title="Number of Scenarios",
        height=500,
        bargap=0.02
    )

    st.plotly_chart(
        fig_risk_distribution,
        width="stretch"
    , theme=None)

    # RISK METHODOLOGY COMPARISON

    st.subheader("Risk Methodology Comparison")

    df_risk_comparison = pd.DataFrame({
        "Method": [
            "Delta-Normal",
            "Monte Carlo",
            "Synthetic Historical"
        ],
        "VaR": [
            param_risk["VaR"],
            mc_stats["VaR"],
            hist_stats["VaR"]
        ],
        "Expected Shortfall": [
            param_risk["Expected Shortfall"],
            mc_stats["Expected Shortfall"],
            hist_stats["Expected Shortfall"]
        ]
    })

    fig_risk_comparison = go.Figure()

    fig_risk_comparison.add_trace(
        go.Bar(
            x=df_risk_comparison["Method"],
            y=df_risk_comparison["VaR"],
            name="Value at Risk",
            marker_color="#00D4AA"
        )
    )

    fig_risk_comparison.add_trace(
        go.Bar(
            x=df_risk_comparison["Method"],
            y=df_risk_comparison["Expected Shortfall"],
            name="Expected Shortfall",
            marker_color="#FF9F43"
        )
    )

    fig_risk_comparison.update_layout(
        template="cn_terminal",
        barmode="group",
        yaxis_title="Estimated Loss (€)",
        height=450
    )

    st.plotly_chart(
        fig_risk_comparison,
        width="stretch"
    , theme=None)

    st.dataframe(
        df_risk_comparison.round(4),
        width="stretch",
        hide_index=True
    )

    # CONFIDENCE LEVEL SENSITIVITY

    st.subheader("Confidence Level Sensitivity")

    confidence_results = []

    for conf in [
        0.90, 0.925, 0.95,
        0.975, 0.99, 0.995, 0.999
    ]:

        result = risk_statistics(
            risk_pnl,
            confidence=conf
        )

        confidence_results.append({
            "Confidence": conf * 100,
            "VaR": result["VaR"],
            "Expected Shortfall":
                result["Expected Shortfall"]
        })

    df_confidence = pd.DataFrame(
        confidence_results
    )

    fig_confidence = go.Figure()

    fig_confidence.add_trace(
        go.Scatter(
            x=df_confidence["Confidence"],
            y=df_confidence["VaR"],
            mode="lines+markers",
            name="VaR",
            line=dict(
                color="#00D4AA",
                width=3
            )
        )
    )

    fig_confidence.add_trace(
        go.Scatter(
            x=df_confidence["Confidence"],
            y=df_confidence["Expected Shortfall"],
            mode="lines+markers",
            name="Expected Shortfall",
            line=dict(
                color="#FF9F43",
                width=3
            )
        )
    )

    fig_confidence.update_layout(
        template="cn_terminal",
        xaxis_title="Confidence Level (%)",
        yaxis_title="Estimated Loss (€)",
        height=400
    )

    st.plotly_chart(
        fig_confidence,
        width="stretch"
    , theme=None)

    # RISK HORIZON ANALYSIS

    st.subheader("Risk Horizon Analysis")

    if st.button(
        "Run Horizon Analysis",
        key="run_horizon_analysis"
    ):

        horizon_results = []

        for days in [1, 2, 5, 10, 20, 30, 60]:

            if days / 252 > T:
                continue

            horizon_result = monte_carlo_var(
                risk_legs,
                S=S,
                T=T,
                r=r,
                sigma=sigma,
                horizon_days=days,
                confidence=risk_confidence,
                n_simulations=risk_simulations,
                seed=int(risk_seed)
            )

            stats = horizon_result["statistics"]

            horizon_results.append({
                "Horizon": days,
                "VaR": stats["VaR"],
                "Expected Shortfall":
                    stats["Expected Shortfall"]
            })

        df_horizon = pd.DataFrame(
            horizon_results
        )

        fig_horizon = go.Figure()

        for measure, color in [
            ("VaR", "#00D4AA"),
            ("Expected Shortfall", "#FF9F43")
        ]:

            fig_horizon.add_trace(
                go.Scatter(
                    x=df_horizon["Horizon"],
                    y=df_horizon[measure],
                    mode="lines+markers",
                    name=measure,
                    line=dict(
                        color=color,
                        width=3
                    )
                )
            )

        fig_horizon.update_layout(
            template="cn_terminal",
            xaxis_title="Risk Horizon (Trading Days)",
            yaxis_title="Estimated Loss (€)",
            height=400
        )

        st.plotly_chart(
            fig_horizon,
            width="stretch"
        , theme=None)

    # DISTRIBUTION STATISTICS

    st.subheader("P&L Distribution Statistics")

    df_risk_statistics = pd.DataFrame({
        "Metric": [
            "Mean P&L",
            "P&L Standard Deviation",
            "Worst Simulated P&L",
            "Best Simulated P&L",
            "Probability of Loss",
            "Number of Scenarios"
        ],
        "Monte Carlo": [
            f"€{mc_stats['Mean PnL']:,.2f}",
            f"€{mc_stats['PnL Volatility']:,.2f}",
            f"€{mc_stats['Worst PnL']:,.2f}",
            f"€{mc_stats['Best PnL']:,.2f}",
            f"{mc_stats['Probability of Loss']:.2%}",
            f"{mc_stats['Observations']:,}"
        ],
        "Synthetic Historical": [
            f"€{hist_stats['Mean PnL']:,.2f}",
            f"€{hist_stats['PnL Volatility']:,.2f}",
            f"€{hist_stats['Worst PnL']:,.2f}",
            f"€{hist_stats['Best PnL']:,.2f}",
            f"{hist_stats['Probability of Loss']:.2%}",
            f"{hist_stats['Observations']:,}"
        ]
    })

    st.dataframe(
        df_risk_statistics,
        width="stretch",
        hide_index=True
    )

    # EXPORT RISK REPORT

    st.subheader("Risk Report Export")

    export1, export2 = st.columns(2)

    export1.download_button(
        label="Export Risk Comparison — CSV",
        data=df_risk_comparison.to_csv(index=False),
        file_name="cn_quant_lab_risk_report.csv",
        mime="text/csv"
    )

    df_risk_scenarios = pd.DataFrame({
        "Future Spot": mc_risk["future_spots"],
        "Portfolio PnL": risk_pnl
    })

    export2.download_button(
        label="Export Monte Carlo Scenarios — CSV",
        data=df_risk_scenarios.to_csv(index=False),
        file_name="cn_quant_lab_risk_scenarios.csv",
        mime="text/csv"
    )

    # MODEL LIMITATIONS

    if abs(param_risk["Portfolio Delta"]) < 0.01:

        st.warning(
            "Near-zero Delta detected. "
            "Delta-Normal VaR may significantly "
            "underestimate nonlinear option risk."
        )

    if risk_confidence >= 0.999:

        st.warning(
            "Extreme confidence level selected. "
            "Historical tail estimates are unreliable "
            "with limited observations."
        )

    st.info(
        "Research model only. Historical simulation "
        "currently uses synthetic returns. "
        "Interest rates and implied volatility are fixed. "
        "Delta-Normal VaR excludes Gamma and Theta effects. "
        "This is not a regulatory capital model."
    )

