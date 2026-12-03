
import streamlit as st


COMMANDS = {
    "HOME": "Terminal Overview",
    "OVME": "Option Valuation",
    "PAY": "Payoff & PnL",
    "GRKS": "Greeks Analytics",
    "MC": "Monte Carlo",
    "VOL": "Volatility Surface",
    "HDG": "Dynamic Hedging",
    "STR": "Strategy Builder",
    "BT": "Backtesting",
    "VAR": "Portfolio Risk",
    "STRS": "Stress Testing",
    "MKT": "Market Data"
}


DESKS = {
    "GENERAL": ["HOME"],

    "DERIVATIVES ANALYTICS": [
        "OVME", "PAY", "GRKS", "MC", "VOL"
    ],

    "TRADING & STRUCTURING": [
        "HDG", "STR", "BT"
    ],

    "RISK MANAGEMENT": [
        "VAR", "STRS"
    ],

    "MARKET INTELLIGENCE": [
        "MKT"
    ]
}


def select_command(command):

    st.session_state.active_command = command


def render_navigation():

    if "active_command" not in st.session_state:

        st.session_state.active_command = "HOME"

    with st.sidebar:

        st.markdown("### CNQL / TERMINAL")

        with st.form("command_form", clear_on_submit=True):

            command = st.text_input(
                "COMMAND",
                placeholder="OVME / VAR / MKT..."
            )

            submitted = st.form_submit_button(
                "EXECUTE"
            )

        if submitted:

            command = command.strip().upper()

            if command in COMMANDS:

                select_command(command)

            else:

                st.error("UNKNOWN COMMAND")

        st.divider()

        for desk, commands in DESKS.items():

            st.markdown(f"#### {desk}")

            for code in commands:

                active = (
                    st.session_state.active_command
                    == code
                )

                st.button(
                    f"{code} | {COMMANDS[code]}",
                    key=f"nav_{code}",
                    type="primary" if active else "secondary",
                    width="stretch",
                    on_click=select_command,
                    args=(code,)
                )

        st.divider()

        st.caption(
            "CN QUANT LAB | TERMINAL V1.0.0"
        )

    return st.session_state.active_command
