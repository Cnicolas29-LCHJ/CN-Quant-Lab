
from pathlib import Path
from datetime import datetime, timezone

import streamlit as st
import plotly.io as pio
import plotly.graph_objects as go


# CN QUANT LAB V1.0.0
# INSTITUTIONAL DESIGN SYSTEM

COLORS = {
    "background": "#090909",
    "panel": "#101010",
    "border": "#292929",
    "primary": "#FF9900",
    "text": "#D0D0D0",
    "muted": "#929292",
    "positive": "#00C978",
    "negative": "#FF5050",
    "blue": "#5794F2",
    "yellow": "#FFD166",
    "purple": "#B084F5"
}


# CSS LOADER

def load_terminal_theme():

    root = Path(__file__).resolve().parents[1]
    css_path = root / "assets" / "terminal.css"

    if css_path.exists():

        css = css_path.read_text(encoding="utf-8")

        st.markdown(
            f"<style>{css}</style>",
            unsafe_allow_html=True
        )

    else:
        st.warning("Terminal stylesheet unavailable.")


# PLOTLY DESIGN SYSTEM

def configure_plotly():

    axis_style = dict(
        gridcolor="#222222",
        gridwidth=0.5,
        linecolor="#383838",
        linewidth=0.5,
        showline=True,
        tickfont=dict(
            size=9,
            color=COLORS["muted"]
        ),
        ticks="outside",
        ticklen=3,
        tickwidth=0.5,
        tickcolor="#555555",
        zerolinecolor="#444444",
        zerolinewidth=0.5,
        title=dict(
            font=dict(
                size=10,
                color=COLORS["muted"]
            )
        )
    )

    template = go.layout.Template(

        layout=go.Layout(

            paper_bgcolor=COLORS["background"],
            plot_bgcolor=COLORS["background"],

            font=dict(
                family="Menlo, Monaco, monospace",
                size=10,
                color=COLORS["text"]
            ),

            colorway=[
                COLORS["primary"],
                COLORS["positive"],
                COLORS["blue"],
                COLORS["negative"],
                COLORS["purple"],
                COLORS["yellow"]
            ],

            title=dict(
                x=0.015,
                xanchor="left",
                font=dict(
                    size=11,
                    color=COLORS["primary"]
                )
            ),

            xaxis=axis_style,

            yaxis=axis_style,

            legend=dict(
                orientation="h",
                bgcolor="rgba(0,0,0,0)",
                font=dict(
                    size=9,
                    color=COLORS["muted"]
                )
            ),

            hoverlabel=dict(
                bgcolor="#141414",
                bordercolor="#555555",
                font=dict(
                    family="Menlo, monospace",
                    size=10,
                    color="#EEEEEE"
                )
            ),

            margin=dict(
                l=40,
                r=15,
                t=30,
                b=30
            ),

            hovermode="closest"

        ),

        data=dict(
            scatter=[
                go.Scatter(
                    line=dict(width=1.3),
                    marker=dict(size=4)
                )
            ],

            bar=[
                go.Bar(
                    marker=dict(
                        line=dict(width=0)
                    )
                )
            ],

            candlestick=[
                go.Candlestick(
                    increasing=dict(
                        line=dict(
                            color=COLORS["positive"],
                            width=1
                        ),
                        fillcolor=COLORS["positive"]
                    ),
                    decreasing=dict(
                        line=dict(
                            color=COLORS["negative"],
                            width=1
                        ),
                        fillcolor=COLORS["negative"]
                    )
                )
            ]
        )
    )

    pio.templates["cn_terminal"] = template
    pio.templates.default = "cn_terminal"


# TERMINAL HEADER
def terminal_header():

    utc_time = datetime.now(timezone.utc).strftime(
        "%d %b %Y | %H:%M UTC"
    ).upper()

    html = (
        '<div class="terminal-header">'
        '<span class="terminal-brand">CN QUANT LAB</span>'
        '<span class="terminal-status">'
        f'● TERMINAL ACTIVE | {utc_time}'
        '</span>'
        '</div>'
        '<div class="terminal-bar">'
        'CNQL / GLOBAL MARKETS / DERIVATIVES / '
        'TRADING / RISK ANALYTICS'
        '</div>'
    )

    st.markdown(html, unsafe_allow_html=True)




# TERMINAL FOOTER

def terminal_footer():

    st.markdown(
        """
        <div class="terminal-footer">
            CN QUANT LAB V1.0.0 |
            INDEPENDENT QUANTITATIVE RESEARCH |
            EDUCATIONAL USE
        </div>
        """,
        unsafe_allow_html=True
    )
