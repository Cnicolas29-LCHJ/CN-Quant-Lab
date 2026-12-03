import streamlit as st
import numpy as np
import plotly.graph_objects as go
from engines.pricing.monte_carlo import monte_carlo_price, simulate_paths

def render(S, K, T, r, sigma, option_type, premium):

    st.subheader("Monte Carlo Pricing Engine")

    st.caption(
        "Risk-neutral simulation | Geometric Brownian Motion"
    )

    c1, c2, c3 = st.columns(3)

    n_simulations = c1.selectbox(
        "Number of simulations",
        [1000, 10000, 50000, 100000, 500000, 1000000],
        index=3
    )

    n_paths = c2.slider(
        "Displayed paths", 10, 200, 50
    )

    seed = c3.number_input(
        "Random seed",
        min_value=0,
        max_value=1000000,
        value=42,
        step=1
    )

    result = monte_carlo_price(
        S, K, T, r, sigma,
        option_type,
        n_simulations,
        seed
    )

    mc_price = result["price"]
    bs_price = premium

    error = abs(mc_price - bs_price)

    # PRICING METRICS

    m1, m2, m3, m4 = st.columns(4)

    m1.metric(
        "Monte Carlo",
        f"€{mc_price:.4f}"
    )

    m2.metric(
        "Black-Scholes",
        f"€{bs_price:.4f}"
    )

    m3.metric(
        "Absolute Error",
        f"€{error:.4f}"
    )

    m4.metric(
        "Standard Error",
        f"€{result['standard_error']:.4f}"
    )

    st.divider()

    # CONFIDENCE INTERVAL

    st.subheader("Statistical Validation")

    lower = result["ci_lower"]
    upper = result["ci_upper"]

    st.write(
        f"95% Confidence Interval: "
        f"[€{lower:.4f} ; €{upper:.4f}]"
    )

    if lower <= bs_price <= upper:
        st.success(
            "Black-Scholes benchmark is inside "
            "the confidence interval."
        )
    else:
        st.warning(
            "Black-Scholes benchmark is outside "
            "the confidence interval."
        )

    # STOCHASTIC PATHS

    st.subheader("Stochastic Asset Price Paths")

    time, paths = simulate_paths(
        S, T, r, sigma,
        n_paths=n_paths,
        n_steps=252,
        seed=seed + 1
    )

    fig_paths = go.Figure()

    for i in range(n_paths):

        fig_paths.add_trace(go.Scatter(
            x=time,
            y=paths[:, i],
            mode="lines",
            line=dict(width=1),
            opacity=0.45,
            showlegend=False
        ))

    fig_paths.add_hline(
        y=K,
        line_dash="dash",
        line_color="#FF9F43",
        annotation_text="Strike"
    )

    fig_paths.update_layout(
        template="cn_terminal",
        xaxis_title="Time (Years)",
        yaxis_title="Asset Price (€)",
        height=500
    )

    st.plotly_chart(
        fig_paths, width="stretch"
    , theme=None)

    # DISTRIBUTIONS

    left, right = st.columns(2)

    with left:

        st.subheader("Terminal Price Distribution")

        fig_dist = go.Figure()

        fig_dist.add_trace(go.Histogram(
            x=result["terminal_prices"],
            nbinsx=70,
            marker_color="#00D4AA"
        ))

        fig_dist.add_vline(
            x=K,
            line_dash="dash",
            line_color="#FF9F43"
        )

        fig_dist.update_layout(
            template="cn_terminal",
            xaxis_title="Terminal Price (€)",
            yaxis_title="Frequency"
        )

        st.plotly_chart(
            fig_dist, width="stretch"
        , theme=None)

    with right:

        st.subheader("Discounted Payoff Distribution")

        fig_payoff = go.Figure()

        fig_payoff.add_trace(go.Histogram(
            x=result["discounted_payoffs"],
            nbinsx=70,
            marker_color="#6495ED"
        ))

        fig_payoff.update_layout(
            template="cn_terminal",
            xaxis_title="Discounted Payoff (€)",
            yaxis_title="Frequency"
        )

        st.plotly_chart(
            fig_payoff, width="stretch"
        , theme=None)

    # CONVERGENCE ANALYSIS

    st.subheader("Monte Carlo Convergence")

    discounted = result["discounted_payoffs"]

    counts = np.unique(
        np.geomspace(
            100, n_simulations, 150
        ).astype(int)
    )

    cumulative = np.cumsum(discounted)

    estimates = (
        cumulative[counts - 1] / counts
    )

    fig_conv = go.Figure()

    fig_conv.add_trace(go.Scatter(
        x=counts,
        y=estimates,
        name="Monte Carlo Estimate",
        line=dict(
            color="#00D4AA",
            width=2
        )
    ))

    fig_conv.add_hline(
        y=bs_price,
        line_dash="dash",
        line_color="#FF9F43",
        annotation_text="Black-Scholes"
    )

    fig_conv.update_layout(
        template="cn_terminal",
        xaxis_type="log",
        xaxis_title="Number of Simulations",
        yaxis_title="Option Price (€)",
        height=450
    )

    st.plotly_chart(
        fig_conv, width="stretch"
    , theme=None)

    st.caption(
        "Model assumptions: constant volatility, "
        "constant risk-free rate, no dividends "
        "and European exercise."
    )

