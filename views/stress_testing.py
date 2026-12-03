import streamlit as st
import numpy as np
import pandas as pd
import plotly.graph_objects as go
from engines.risk.stress_testing import stress_test, stress_matrix, stress_attribution, run_scenario_analysis

def render(S, K, T, r, sigma, option_type, legs, risk_legs):

    st.header("Stress Testing & Scenario Analysis")

    st.caption(
        "Multi-factor shocks | Full revaluation | "
        "Crisis scenarios | P&L attribution"
    )

    # PORTFOLIO CONFIGURATION

    st.subheader("Portfolio Configuration")

    stress_portfolio = st.radio(
        "Select Portfolio",
        [
            "Current Strategy",
            "Risk Management Portfolio",
            "Long Option",
            "Short Option",
            "Equity Position"
        ],
        horizontal=True,
        key="stress_portfolio"
    )

    if stress_portfolio == "Current Strategy":

        stress_legs = list(legs)

    elif stress_portfolio == "Risk Management Portfolio":

        stress_legs = list(risk_legs)

    else:

        stress_quantity = st.number_input(
            "Position Size",
            min_value=1,
            max_value=100000,
            value=100,
            step=1,
            key="stress_quantity"
        )

        if stress_portfolio == "Long Option":

            stress_legs = [
                (option_type, K, stress_quantity)
            ]

        elif stress_portfolio == "Short Option":

            stress_legs = [
                (option_type, K, -stress_quantity)
            ]

        else:

            stress_legs = [
                ("stock", S, stress_quantity)
            ]

    st.dataframe(
        pd.DataFrame(
            stress_legs,
            columns=[
                "Instrument",
                "Strike / Reference",
                "Signed Quantity"
            ]
        ),
        width="stretch",
        hide_index=True
    )

    # CUSTOM STRESS SCENARIO

    st.subheader("Custom Market Shocks")

    sh1, sh2 = st.columns(2)

    with sh1:

        spot_shock = st.slider(
            "Spot Shock (%)",
            -80.0, 100.0, -20.0,
            step=1.0,
            key="stress_spot"
        ) / 100

        min_vol_shock = -min(
            50.0, sigma * 100 * 0.95
        )

        vol_shock = st.slider(
            "Volatility Shock (Percentage Points)",
            min_value=float(min_vol_shock),
            max_value=100.0,
            value=15.0,
            step=0.1,
            key="stress_vol"
        ) / 100

    with sh2:

        rate_shock = st.slider(
            "Interest Rate Shock (bps)",
            -500, 500, 100,
            step=25,
            key="stress_rate"
        ) / 10000

        max_elapsed = max(
            0, min(365, int(T * 365))
        )

        days_elapsed = st.number_input(
            "Calendar Days Elapsed",
            min_value=0,
            max_value=max_elapsed,
            value=min(10, max_elapsed),
            step=1,
            key="stress_time"
        )

    stress_result = stress_test(
        stress_legs,
        S=S,
        T=T,
        r=r,
        sigma=sigma,
        spot_shock=spot_shock,
        vol_shock=vol_shock,
        rate_shock=rate_shock,
        days_elapsed=days_elapsed
    )

    # KEY PERFORMANCE INDICATORS

    st.divider()

    st.subheader("Stress Test Results")

    sk1, sk2, sk3, sk4 = st.columns(4)

    sk1.metric(
        "Initial Portfolio Value",
        f"€{stress_result['Initial Value']:,.2f}"
    )

    sk2.metric(
        "Stressed Portfolio Value",
        f"€{stress_result['Stressed Value']:,.2f}"
    )

    sk3.metric(
        "Stressed P&L",
        f"€{stress_result['PnL']:,.2f}"
    )

    sk4.metric(
        "Stress Loss",
        f"€{max(0, stress_result['Loss']):,.2f}"
    )

    sm1, sm2, sm3, sm4 = st.columns(4)

    sm1.metric(
        "Stressed Spot",
        f"€{stress_result['Spot']:,.2f}",
        delta=f"{spot_shock:.1%}"
    )

    sm2.metric(
        "Stressed Volatility",
        f"{stress_result['Volatility']:.2%}",
        delta=f"{vol_shock * 100:+.1f} pp",
        delta_color="off"
    )

    sm3.metric(
        "Stressed Interest Rate",
        f"{stress_result['Interest Rate']:.2%}",
        delta=f"{rate_shock * 10000:+.0f} bps",
        delta_color="off"
    )

    sm4.metric(
        "Remaining Maturity",
        f"{stress_result['Remaining Maturity']:.4f} Y"
    )

    # STRESS MATRIX

    st.subheader("Spot / Volatility Stress Matrix")

    stress_grid = stress_matrix(
        stress_legs,
        S=S,
        T=T,
        r=r,
        sigma=sigma,
        spot_shocks=np.linspace(
            -0.50, 0.50, 21
        ),
        vol_shocks=np.linspace(
            min_vol_shock / 100,
            0.60,
            17
        ),
        rate_shock=rate_shock,
        days_elapsed=days_elapsed
    )

    stress_pivot = stress_grid.pivot(
        index="Volatility Shock (pp)",
        columns="Spot Shock (%)",
        values="PnL"
    )

    stress_limit = max(
        1e-8,
        float(
            np.nanmax(
                np.abs(stress_pivot.to_numpy())
            )
        )
    )

    fig_stress_matrix = go.Figure(
        go.Heatmap(
            x=stress_pivot.columns,
            y=stress_pivot.index,
            z=stress_pivot.to_numpy(),
            colorscale=[
                [0.0, "#FF5252"],
                [0.5, "#172331"],
                [1.0, "#00D4AA"]
            ],
            zmin=-stress_limit,
            zmax=stress_limit,
            colorbar=dict(
                title="P&L (€)"
            ),
            hovertemplate=(
                "Spot Shock: %{x:.1f}%<br>"
                "Volatility Shock: %{y:.1f} pp<br>"
                "Portfolio P&L: €%{z:,.2f}"
                "<extra></extra>"
            )
        )
    )

    fig_stress_matrix.update_layout(
        template="cn_terminal",
        xaxis_title="Spot Shock (%)",
        yaxis_title="Volatility Shock (pp)",
        height=550
    )

    st.plotly_chart(
        fig_stress_matrix,
        width="stretch"
    , theme=None)

    # 3D STRESS SURFACE

    st.subheader("3D Portfolio Stress Surface")

    fig_stress_surface = go.Figure(
        go.Surface(
            x=stress_pivot.columns.to_numpy(),
            y=stress_pivot.index.to_numpy(),
            z=stress_pivot.to_numpy(),
            colorscale=[
                [0.0, "#FF5252"],
                [0.5, "#172331"],
                [1.0, "#00D4AA"]
            ],
            cmin=-stress_limit,
            cmax=stress_limit,
            colorbar=dict(
                title="P&L (€)"
            )
        )
    )

    fig_stress_surface.update_layout(
        template="cn_terminal",
        height=650,
        scene=dict(
            xaxis_title="Spot Shock (%)",
            yaxis_title="Volatility Shock (pp)",
            zaxis_title="Portfolio P&L (€)",
            camera=dict(
                eye=dict(
                    x=1.6,
                    y=1.6,
                    z=1.1
                )
            )
        )
    )

    st.plotly_chart(
        fig_stress_surface,
        width="stretch"
    , theme=None)

    # PNL ATTRIBUTION

    st.divider()

    st.subheader("Risk Factor P&L Attribution")

    attribution_df = stress_attribution(
        stress_legs,
        S=S,
        T=T,
        r=r,
        sigma=sigma,
        spot_shock=spot_shock,
        vol_shock=vol_shock,
        rate_shock=rate_shock,
        days_elapsed=days_elapsed
    )

    fig_attribution = go.Figure(
        go.Waterfall(
            orientation="v",
            measure=[
                "relative"
            ] * len(attribution_df) + ["total"],
            x=(
                attribution_df["Risk Factor"].tolist()
                + ["Total Stressed P&L"]
            ),
            y=(
                attribution_df["PnL Contribution"].tolist()
                + [0]
            ),
            increasing=dict(
                marker=dict(color="#00D4AA")
            ),
            decreasing=dict(
                marker=dict(color="#FF5252")
            ),
            totals=dict(
                marker=dict(color="#6495ED")
            ),
            connector=dict(
                line=dict(
                    color="gray",
                    dash="dot"
                )
            )
        )
    )

    fig_attribution.update_layout(
        template="cn_terminal",
        yaxis_title="P&L Contribution (€)",
        height=500
    )

    st.plotly_chart(
        fig_attribution,
        width="stretch"
    , theme=None)

    st.dataframe(
        attribution_df.round(4),
        width="stretch",
        hide_index=True
    )

    # ATTRIBUTION RECONCILIATION

    reconciliation_error = abs(
        attribution_df["PnL Contribution"].sum()
        - stress_result["PnL"]
    )

    if np.isclose(
        reconciliation_error,
        0,
        atol=1e-8
    ):

        st.success(
            "P&L attribution reconciliation: PASSED"
        )

    else:

        st.error(
            f"Reconciliation error: "
            f"{reconciliation_error:.10f}"
        )

    # CRISIS SCENARIOS

    st.divider()

    st.subheader("Crisis-Inspired Scenario Analysis")

    scenario_df = run_scenario_analysis(
        stress_legs,
        S=S,
        T=T,
        r=r,
        sigma=sigma
    )

    valid_scenarios = scenario_df.dropna(
        subset=["PnL"]
    ).sort_values("PnL")

    worst_scenario = valid_scenarios.iloc[0]

    best_scenario = valid_scenarios.iloc[-1]

    sc1, sc2 = st.columns(2)

    sc1.metric(
        "Worst Scenario",
        f"€{worst_scenario['PnL']:,.2f}"
    )

    sc1.caption(
        worst_scenario["Scenario"]
    )

    sc2.metric(
        "Best Scenario",
        f"€{best_scenario['PnL']:,.2f}"
    )

    sc2.caption(
        best_scenario["Scenario"]
    )

    fig_crisis = go.Figure(
        go.Bar(
            x=valid_scenarios["PnL"],
            y=valid_scenarios["Scenario"],
            orientation="h",
            marker_color=[
                "#00D4AA" if x >= 0
                else "#FF5252"
                for x in valid_scenarios["PnL"]
            ],
            text=[
                f"€{x:,.2f}"
                for x in valid_scenarios["PnL"]
            ],
            textposition="auto"
        )
    )

    fig_crisis.add_vline(
        x=0,
        line_dash="dash",
        line_color="gray"
    )

    fig_crisis.update_layout(
        template="cn_terminal",
        xaxis_title="Scenario P&L (€)",
        height=550,
        margin=dict(l=20, r=20)
    )

    st.plotly_chart(
        fig_crisis,
        width="stretch"
    , theme=None)

    st.dataframe(
        scenario_df.round(4),
        width="stretch",
        hide_index=True
    )

    # REPORT EXPORT

    st.subheader("Stress Testing Report")

    ex1, ex2, ex3 = st.columns(3)

    ex1.download_button(
        label="Export Stress Matrix",
        data=stress_grid.to_csv(index=False),
        file_name="cn_quant_lab_stress_matrix.csv",
        mime="text/csv"
    )

    ex2.download_button(
        label="Export Crisis Scenarios",
        data=scenario_df.to_csv(index=False),
        file_name="cn_quant_lab_crisis_scenarios.csv",
        mime="text/csv"
    )

    ex3.download_button(
        label="Export P&L Attribution",
        data=attribution_df.to_csv(index=False),
        file_name="cn_quant_lab_pnl_attribution.csv",
        mime="text/csv"
    )

    st.info(
        "Research stress testing model. "
        "Crisis-inspired scenarios are hypothetical "
        "and are not calibrated historical events. "
        "Volatility shocks are absolute percentage "
        "point changes. Interest rate shocks are "
        "expressed in basis points. "
        "Time decay uses calendar days. "
        "Liquidity, credit and correlation risks "
        "are not included."
    )

