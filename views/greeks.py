import streamlit as st
import plotly.graph_objects as go
from engines.pricing.greeks import calculate_greeks

def render(K, T, r, sigma, option_type, spots):

    selected_greek = st.selectbox(
        "Select a Greek",
        ["Delta", "Gamma", "Vega", "Theta", "Rho"]
    )

    values = [
        calculate_greeks(
            x, K, T, r, sigma, option_type
        )[selected_greek]
        for x in spots
    ]

    fig = go.Figure()

    fig.add_trace(go.Scatter(
        x=spots,
        y=values,
        name=selected_greek,
        line=dict(color="#00D4AA", width=3)
    ))

    fig.add_vline(x=K, line_dash="dash")

    fig.update_layout(
        title=f"{selected_greek} Sensitivity",
        xaxis_title="Underlying Price (€)",
        yaxis_title=selected_greek,
        template="cn_terminal"
    )

    st.plotly_chart(fig, width="stretch", theme=None)

