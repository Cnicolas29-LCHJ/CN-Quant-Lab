
import numpy as np
import pandas as pd
import pytest

from engines.trading.delta_hedging import dynamic_delta_hedging
from engines.pricing.black_scholes import black_scholes


# ==========================================
# SHARED HEDGING SIMULATION
# ==========================================

@pytest.fixture(scope="module")
def hedge():

    return dynamic_delta_hedging(
        S=100,
        K=100,
        T=1,
        r=0.05,
        sigma=0.20,
        option_type="call",
        n_steps=252,
        hedge_frequency=1,
        transaction_cost=0.001,
        seed=42
    )


# ==========================================
# SIMULATION INTEGRITY
# ==========================================

def test_number_of_observations(hedge):
    assert len(hedge) == 253


def test_required_columns(hedge):

    required = {
        "Time",
        "Spot",
        "Option Price",
        "Option Delta",
        "Shares Held",
        "Net Delta",
        "Cash Account",
        "Hedged PnL",
        "Unhedged PnL",
        "Transaction Costs",
        "Turnover"
    }

    assert required.issubset(hedge.columns)


def test_finite_values(hedge):

    numeric = hedge.select_dtypes(
        include="number"
    )

    assert np.isfinite(numeric.to_numpy()).all()


def test_positive_spot(hedge):
    assert (hedge["Spot"] > 0).all()


def test_initial_spot(hedge):
    assert hedge["Spot"].iloc[0] == pytest.approx(100)


def test_time_grid(hedge):

    assert hedge["Time"].iloc[0] == pytest.approx(0)
    assert hedge["Time"].iloc[-1] == pytest.approx(1)
    assert (np.diff(hedge["Time"]) > 0).all()


# ==========================================
# DELTA NEUTRALITY
# ==========================================

def test_initial_delta_neutrality(hedge):

    assert hedge["Net Delta"].iloc[0] == pytest.approx(
        0, abs=1e-8
    )


def test_daily_delta_neutrality(hedge):

    assert np.allclose(
        hedge["Net Delta"].iloc[:-1],
        0,
        atol=1e-8
    )


def test_hedge_position_consistency(hedge):

    assert np.allclose(
        hedge["Shares Held"].iloc[:-1],
        hedge["Option Delta"].iloc[:-1],
        atol=1e-8
    )


# ==========================================
# TRANSACTION COSTS
# ==========================================

def test_nonnegative_transaction_costs(hedge):

    assert (
        hedge["Transaction Costs"] >= 0
    ).all()


def test_nonnegative_turnover(hedge):

    assert (hedge["Turnover"] >= 0).all()


def test_zero_transaction_costs():

    df = dynamic_delta_hedging(
        transaction_cost=0,
        seed=42
    )

    assert np.allclose(
        df["Transaction Costs"], 0
    )


# ==========================================
# TERMINAL PORTFOLIO ACCOUNTING
# ==========================================

def test_terminal_position_closed(hedge):

    assert hedge["Shares Held"].iloc[-1] == pytest.approx(
        0, abs=1e-8
    )


def test_terminal_net_delta(hedge):

    assert hedge["Net Delta"].iloc[-1] == pytest.approx(
        0, abs=1e-8
    )


def test_terminal_cash_reconciliation(hedge):

    assert hedge["Hedged PnL"].iloc[-1] == pytest.approx(
        hedge["Cash Account"].iloc[-1],
        abs=1e-8
    )


# ==========================================
# REPRODUCIBILITY
# ==========================================

def test_same_seed_reproducibility():

    first = dynamic_delta_hedging(seed=42)
    second = dynamic_delta_hedging(seed=42)

    pd.testing.assert_frame_equal(first, second)


def test_different_market_paths():

    first = dynamic_delta_hedging(seed=42)
    second = dynamic_delta_hedging(seed=123)

    assert not np.array_equal(
        first["Spot"].to_numpy(),
        second["Spot"].to_numpy()
    )


# ==========================================
# TRANSACTION COST IMPACT
# ==========================================

def test_costs_reduce_terminal_pnl():

    free = dynamic_delta_hedging(
        transaction_cost=0,
        seed=42
    )

    costly = dynamic_delta_hedging(
        transaction_cost=0.005,
        seed=42
    )

    assert (
        costly["Hedged PnL"].iloc[-1]
        < free["Hedged PnL"].iloc[-1]
    )


# ==========================================
# CALL AND PUT HEDGING
# ==========================================

@pytest.mark.parametrize(
    "option_type", ["call", "put"]
)
def test_initial_option_price(option_type):

    df = dynamic_delta_hedging(
        S=100,
        K=100,
        T=1,
        r=0.05,
        sigma=0.20,
        option_type=option_type,
        seed=42
    )

    theoretical = black_scholes(
        100, 100, 1, 0.05, 0.20,
        option_type
    )

    assert df["Option Price"].iloc[0] == pytest.approx(
        theoretical, abs=1e-8
    )
