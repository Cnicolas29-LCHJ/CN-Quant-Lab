import streamlit as st
import numpy as np
import plotly.graph_objects as go

def render(K, option_type, premium, spots):

    if option_type == "call":
        payoff = np.maximum(spots - K, 0)
    else:
        payoff = np.maximum(K - spots, 0)

    pnl = payoff - premium

    fig = go.Figure()

    fig.add_trace(go.Scatter(
        x=spots,
        y=payoff,
        name="Payoff",
        line=dict(color="#6495ED")
    ))

    fig.add_trace(go.Scatter(
        x=spots,
        y=pnl,
        name="Profit & Loss",
        line=dict(color="#00D4AA", width=3)
    ))

    fig.add_hline(y=0, line_dash="dash")
    fig.add_vline(x=K, line_dash="dash")

    fig.update_layout(
        title="Long Option - PnL at Expiration",
        xaxis_title="Underlying Price at Expiry (€)",
        yaxis_title="Profit / Loss (€)",
        template="cn_terminal"
    )

    st.plotly_chart(fig, width="stretch", theme=None)

