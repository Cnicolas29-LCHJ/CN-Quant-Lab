import streamlit as st
import plotly.graph_objects as go
from engines.pricing.black_scholes import black_scholes

def render(K, T, r, sigma, spots):

    calls = [
        black_scholes(x, K, T, r, sigma, "call")
        for x in spots
    ]

    puts = [
        black_scholes(x, K, T, r, sigma, "put")
        for x in spots
    ]

    fig = go.Figure()

    fig.add_trace(go.Scatter(
        x=spots,
        y=calls,
        name="Call",
        line=dict(color="#00D4AA", width=3)
    ))

    fig.add_trace(go.Scatter(
        x=spots,
        y=puts,
        name="Put",
        line=dict(color="#FF9F43", width=3)
    ))

    fig.add_vline(x=K, line_dash="dash")

    fig.update_layout(
        title="Option Price vs Underlying Price",
        xaxis_title="Underlying Price (€)",
        yaxis_title="Option Premium (€)",
        template="cn_terminal"
    )

    st.plotly_chart(fig, width="stretch", theme=None)

