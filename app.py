from views import overview
from components.theme import load_terminal_theme, configure_plotly, terminal_header
from components.navigation import render_navigation, COMMANDS
import streamlit as st
import numpy as np
from engines.pricing.black_scholes import black_scholes
from engines.pricing.greeks import calculate_greeks
from engines.trading.option_strategies import build_strategy
from views import option_pricing, payoff, greeks, monte_carlo, volatility, hedging, strategies, portfolio_risk, stress_testing, market_data, backtesting

st.set_page_config(page_title="CN Quant Lab Terminal", page_icon="📊", layout="wide", initial_sidebar_state="expanded")
load_terminal_theme()
configure_plotly()
terminal_header()
active = render_navigation()

# Persistent market inputs, shared across all workspaces.
with st.sidebar.expander("MARKET PARAMETERS", expanded=True):
    S = st.number_input("Spot (€)", min_value=50.0, max_value=150.0, value=100.0, step=1.0, key="cn_spot")
    K = st.number_input("Strike (€)", min_value=50.0, max_value=150.0, value=100.0, step=1.0, key="cn_strike")
    T = st.number_input("Maturity (years)", min_value=0.05, max_value=3.0, value=1.0, step=0.05, key="cn_maturity")
    r = st.number_input("Rate (%)", min_value=0.0, max_value=10.0, value=5.0, step=0.1, key="cn_rate") / 100
    sigma = st.number_input("Volatility (%)", min_value=5.0, max_value=80.0, value=20.0, step=0.5, key="cn_vol") / 100
    option_type = st.selectbox("Option", ["call", "put"], key="cn_option")

call = black_scholes(S, K, T, r, sigma, "call")
put = black_scholes(S, K, T, r, sigma, "put")
premium = call if option_type == "call" else put
spots = np.linspace(S * 0.5, S * 1.5, 200)
# Default portfolio until a strategy is configured.
legs = st.session_state.get("cn_strategy_legs", build_strategy("Bull Call Spread", S, 0.10))
risk_legs = st.session_state.get("cn_risk_legs", legs)

st.markdown(f"### {active} / {COMMANDS[active]}")
if active in ("OVME", "GRKS"):
    for col, (label, value) in zip(
        st.columns(4),
        [
            ("SPOT", f"€{S:.2f}"),
            ("CALL", f"€{call:.4f}"),
            ("PUT", f"€{put:.4f}"),
            ("VOL", f"{sigma:.1%}")
        ]
    ):
        col.metric(label, value)

    for col, (label, value) in zip(
        st.columns(5),
        calculate_greeks(S, K, T, r, sigma, option_type).items()
    ):
        col.metric(label, f"{value:.4f}")

if active in ("VAR", "STRS", "MKT"):
    st.caption("Current Strategy uses the last configured strategy, or a default bull call spread. Saved positions retain their strikes when spot changes.")
if active == "STRS":
    st.caption("Risk Management Portfolio uses the last selected risk portfolio, or the current strategy if none was selected.")

routes = {
    'OVME': lambda: option_pricing.render(K, T, r, sigma, spots),
    'PAY': lambda: payoff.render(K, option_type, premium, spots),
    'GRKS': lambda: greeks.render(K, T, r, sigma, option_type, spots),
    'MC': lambda: monte_carlo.render(S, K, T, r, sigma, option_type, premium),
    'VOL': lambda: volatility.render(S, K, T, r, sigma, option_type, call, put),
    'HDG': lambda: hedging.render(S, K, T, r, sigma, option_type),
    'STR': lambda: strategies.render(S, T, r, sigma),
    'VAR': lambda: portfolio_risk.render(S, K, T, r, sigma, option_type, legs),
    'STRS': lambda: stress_testing.render(S, K, T, r, sigma, option_type, legs, risk_legs),
    'MKT': lambda: market_data.render(S, T, r, sigma, legs),
    'BT': lambda: backtesting.render(),
}
if active == "HOME":
    overview.render()
else:
    routes[active]()

st.caption("CN QUANT LAB | RESEARCH TERMINAL V1.0.0")
