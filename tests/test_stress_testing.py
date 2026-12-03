
import numpy as np
import pytest

from engines.pricing.black_scholes import black_scholes

from engines.trading.option_strategies import build_strategy

from engines.risk.stress_testing import (
    stress_test,
    stress_matrix,
    stress_attribution,
    run_scenario_analysis
)


# ==========================================
# SHARED PARAMETERS
# ==========================================

S = 100
T = 1
r = 0.05
sigma = 0.20

STOCK = [("stock", 100, 100)]
CALL = [("call", 100, 1)]
PUT = [("put", 100, 1)]

STRADDLE = build_strategy(
    "Long Straddle", 100, 0.10
)


# ==========================================
# ZERO SHOCK VALIDATION
# ==========================================

@pytest.mark.parametrize(
    "strategy",
    [
        "Long Call",
        "Long Put",
        "Long Straddle",
        "Long Strangle",
        "Long Butterfly",
        "Iron Condor",
        "Bull Call Spread",
        "Bear Put Spread",
        "Collar",
        "Bullish Risk Reversal"
    ]
)
def test_zero_shock(strategy):

    legs = build_strategy(strategy, 100, 0.10)

    result = stress_test(legs)

    assert result["PnL"] == pytest.approx(
        0, abs=1e-8
    )


# ==========================================
# LINEAR STOCK EXPOSURE
# ==========================================

@pytest.mark.parametrize(
    "shock",
    [-0.50, -0.20, -0.10, 0, 0.10, 0.20, 0.50]
)
def test_stock_spot_shock(shock):

    result = stress_test(
        STOCK,
        spot_shock=shock
    )

    expected = 10000 * shock

    assert result["PnL"] == pytest.approx(
        expected, abs=1e-8
    )


def test_stock_volatility_independence():

    result = stress_test(
        STOCK,
        vol_shock=0.15
    )

    assert result["PnL"] == pytest.approx(
        0, abs=1e-8
    )


def test_stock_interest_rate_independence():

    result = stress_test(
        STOCK,
        rate_shock=0.02
    )

    assert result["PnL"] == pytest.approx(
        0, abs=1e-8
    )


def test_stock_time_independence():

    result = stress_test(
        STOCK,
        days_elapsed=30
    )

    assert result["PnL"] == pytest.approx(
        0, abs=1e-8
    )


# ==========================================
# DELTA EXPOSURE
# ==========================================

def test_long_call_positive_spot_shock():

    result = stress_test(
        CALL,
        spot_shock=0.10
    )

    assert result["PnL"] > 0


def test_long_call_negative_spot_shock():

    result = stress_test(
        CALL,
        spot_shock=-0.10
    )

    assert result["PnL"] < 0


def test_long_put_positive_spot_shock():

    result = stress_test(
        PUT,
        spot_shock=0.10
    )

    assert result["PnL"] < 0


def test_long_put_negative_spot_shock():

    result = stress_test(
        PUT,
        spot_shock=-0.10
    )

    assert result["PnL"] > 0


# ==========================================
# VEGA EXPOSURE
# ==========================================

@pytest.mark.parametrize(
    "legs", [CALL, PUT, STRADDLE]
)
def test_positive_volatility_shock(legs):

    result = stress_test(
        legs,
        vol_shock=0.10
    )

    assert result["PnL"] > 0


@pytest.mark.parametrize(
    "legs", [CALL, PUT, STRADDLE]
)
def test_negative_volatility_shock(legs):

    result = stress_test(
        legs,
        vol_shock=-0.05
    )

    assert result["PnL"] < 0


def test_short_straddle_negative_vega():

    legs = build_strategy(
        "Short Straddle", 100, 0.10
    )

    result = stress_test(
        legs,
        vol_shock=0.10
    )

    assert result["PnL"] < 0


# ==========================================
# RHO EXPOSURE
# ==========================================

def test_call_positive_rate_shock():

    result = stress_test(
        CALL,
        rate_shock=0.01
    )

    assert result["PnL"] > 0


def test_put_positive_rate_shock():

    result = stress_test(
        PUT,
        rate_shock=0.01
    )

    assert result["PnL"] < 0


def test_call_negative_rate_shock():

    result = stress_test(
        CALL,
        rate_shock=-0.01
    )

    assert result["PnL"] < 0


def test_put_negative_rate_shock():

    result = stress_test(
        PUT,
        rate_shock=-0.01
    )

    assert result["PnL"] > 0


# ==========================================
# THETA EXPOSURE
# ==========================================

def test_long_call_time_decay():

    result = stress_test(
        CALL,
        days_elapsed=30
    )

    assert result["PnL"] < 0


def test_long_straddle_time_decay():

    result = stress_test(
        STRADDLE,
        days_elapsed=30
    )

    assert result["PnL"] < 0


def test_short_straddle_time_decay():

    legs = build_strategy(
        "Short Straddle", 100, 0.10
    )

    result = stress_test(
        legs,
        days_elapsed=30
    )

    assert result["PnL"] > 0


# ==========================================
# INDEPENDENT PRICING BENCHMARK
# ==========================================

@pytest.mark.parametrize("kind", ["call", "put"])
def test_combined_shock_pricing(kind):

    legs = [(kind, 100, 1)]

    initial = black_scholes(
        100, 100, 1, 0.05, 0.20, kind
    )

    stressed = black_scholes(
        80, 100, 1, 0.06, 0.35, kind
    )

    result = stress_test(
        legs,
        spot_shock=-0.20,
        vol_shock=0.15,
        rate_shock=0.01
    )

    expected = stressed - initial

    assert result["PnL"] == pytest.approx(
        expected, abs=1e-8
    )


# ==========================================
# PORTFOLIO LINEARITY
# ==========================================

def test_position_scaling():

    original = stress_test(
        CALL,
        spot_shock=-0.20,
        vol_shock=0.10
    )

    scaled = stress_test(
        [("call", 100, 10)],
        spot_shock=-0.20,
        vol_shock=0.10
    )

    assert scaled["PnL"] == pytest.approx(
        original["PnL"] * 10
    )


def test_offsetting_positions():

    legs = [
        ("call", 100, 10),
        ("call", 100, -10)
    ]

    result = stress_test(
        legs,
        spot_shock=-0.20,
        vol_shock=0.15,
        rate_shock=0.01,
        days_elapsed=10
    )

    assert result["PnL"] == pytest.approx(
        0, abs=1e-8
    )


def test_long_short_symmetry():

    long = build_strategy(
        "Long Straddle", 100
    )

    short = build_strategy(
        "Short Straddle", 100
    )

    shocks = {
        "spot_shock": -0.20,
        "vol_shock": 0.15,
        "rate_shock": 0.01,
        "days_elapsed": 10
    }

    long_result = stress_test(long, **shocks)
    short_result = stress_test(short, **shocks)

    assert long_result["PnL"] == pytest.approx(
        -short_result["PnL"]
    )


# ==========================================
# STRESS MATRIX
# ==========================================

@pytest.fixture(scope="module")
def matrix():

    return stress_matrix(STRADDLE)


def test_default_matrix_dimensions(matrix):

    assert len(matrix) == 187


def test_matrix_columns(matrix):

    assert set(matrix.columns) == {
        "Spot Shock (%)",
        "Volatility Shock (pp)",
        "PnL"
    }


def test_matrix_unique_scenarios(matrix):

    duplicates = matrix.duplicated(
        subset=[
            "Spot Shock (%)",
            "Volatility Shock (pp)"
        ]
    )

    assert not duplicates.any()


def test_matrix_finite_values(matrix):

    assert np.isfinite(matrix["PnL"]).all()


def test_custom_matrix_dimensions():

    result = stress_matrix(
        STRADDLE,
        spot_shocks=[-0.20, 0, 0.20],
        vol_shocks=[-0.05, 0, 0.10]
    )

    assert len(result) == 9


def test_matrix_zero_shock():

    result = stress_matrix(
        STRADDLE,
        spot_shocks=[0],
        vol_shocks=[0]
    )

    assert result["PnL"].iloc[0] == pytest.approx(
        0, abs=1e-8
    )


def test_matrix_individual_consistency():

    result = stress_matrix(
        STRADDLE,
        spot_shocks=[-0.20],
        vol_shocks=[0.15]
    )

    direct = stress_test(
        STRADDLE,
        spot_shock=-0.20,
        vol_shock=0.15
    )

    assert result["PnL"].iloc[0] == pytest.approx(
        direct["PnL"]
    )


def test_invalid_matrix_scenario():

    result = stress_matrix(
        STRADDLE,
        spot_shocks=[-1.10],
        vol_shocks=[0]
    )

    assert np.isnan(result["PnL"].iloc[0])


# ==========================================
# PNL ATTRIBUTION
# ==========================================

SHOCKS = {
    "spot_shock": -0.20,
    "vol_shock": 0.15,
    "rate_shock": 0.01,
    "days_elapsed": 10
}


@pytest.fixture(scope="module")
def attribution():

    return stress_attribution(
        STRADDLE, **SHOCKS
    )


def test_attribution_dimensions(attribution):

    assert len(attribution) == 5


def test_attribution_factors(attribution):

    assert set(attribution["Risk Factor"]) == {
        "Spot Effect",
        "Volatility Effect",
        "Interest Rate Effect",
        "Time Decay Effect",
        "Interaction Effects"
    }


def test_attribution_finite(attribution):

    assert np.isfinite(
        attribution["PnL Contribution"]
    ).all()


def test_attribution_reconciliation(attribution):

    combined = stress_test(
        STRADDLE, **SHOCKS
    )

    total = attribution[
        "PnL Contribution"
    ].sum()

    assert total == pytest.approx(
        combined["PnL"], abs=1e-8
    )


def test_zero_shock_attribution():

    result = stress_attribution(STRADDLE)

    assert np.allclose(
        result["PnL Contribution"], 0
    )


def test_single_factor_interaction():

    result = stress_attribution(
        STRADDLE,
        spot_shock=-0.20
    )

    interaction = result.loc[
        result["Risk Factor"] == "Interaction Effects",
        "PnL Contribution"
    ].iloc[0]

    assert interaction == pytest.approx(
        0, abs=1e-8
    )


def test_linear_stock_interaction():

    result = stress_attribution(
        STOCK, **SHOCKS
    )

    interaction = result.loc[
        result["Risk Factor"] == "Interaction Effects",
        "PnL Contribution"
    ].iloc[0]

    assert interaction == pytest.approx(
        0, abs=1e-8
    )


# ==========================================
# EXTREME MARKET CONDITIONS
# ==========================================

@pytest.mark.parametrize(
    "spot_shock, vol_shock",
    [
        (-0.50, 0.50),
        (-0.30, 0.30),
        (0.50, 0.20),
        (0.30, -0.10)
    ]
)
def test_extreme_market_scenarios(
    spot_shock, vol_shock
):

    result = stress_test(
        STRADDLE,
        spot_shock=spot_shock,
        vol_shock=vol_shock
    )

    assert np.isfinite(result["PnL"])


# ==========================================
# SCENARIO ANALYSIS
# ==========================================

@pytest.fixture(scope="module")
def scenarios():

    return run_scenario_analysis(STRADDLE)


def test_scenario_analysis_not_empty(scenarios):

    assert len(scenarios) > 0


def test_scenario_analysis_columns(scenarios):

    expected = {
        "Scenario",
        "Spot Shock (%)",
        "Volatility Shock (pp)",
        "Rate Shock (bps)",
        "Days Elapsed",
        "Stressed Value",
        "PnL",
        "Status"
    }

    assert expected.issubset(scenarios.columns)


def test_scenario_names_unique(scenarios):

    assert scenarios["Scenario"].is_unique


def test_valid_scenario_pnl(scenarios):

    valid = scenarios[
        scenarios["Status"] == "Valid"
    ]

    assert len(valid) > 0

    assert np.isfinite(valid["PnL"]).all()
