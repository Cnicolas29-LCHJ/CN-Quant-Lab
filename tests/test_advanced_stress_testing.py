
# CN Quant Lab
# Advanced Stress Testing Validation

import numpy as np
import pytest

from engines.risk.stress_testing import (
    stress_test,
    stress_matrix,
    stress_attribution,
    predefined_scenarios,
    run_scenario_analysis,
)

from engines.pricing.black_scholes import black_scholes
from engines.trading.option_strategies import build_strategy


# ==================================================
# TEST PORTFOLIOS
# ==================================================

STOCK = [("stock", 100, 1)]
CALL = [("call", 100, 1)]
PUT = [("put", 100, 1)]
SHORT_CALL = [("call", 100, -1)]

STRADDLE = [
    ("call", 100, 1),
    ("put", 100, 1),
]


# ==================================================
# 1. INVALID MARKET PARAMETERS
# ==================================================

@pytest.mark.parametrize(
    "parameters",
    [
        {"S": 0},
        {"S": -100},
        {"T": 0},
        {"T": -1},
        {"sigma": 0},
        {"sigma": -0.20},
    ],
)
def test_invalid_stress_market_parameters(parameters):

    with pytest.raises(
        ValueError,
        match="Invalid market parameters",
    ):
        stress_test(CALL, **parameters)


@pytest.mark.parametrize(
    "shock",
    [-1.0, -1.01, -2.0],
)
def test_invalid_spot_shocks(shock):

    with pytest.raises(
        ValueError,
        match="Spot shock",
    ):
        stress_test(CALL, spot_shock=shock)


@pytest.mark.parametrize(
    "days",
    [-1, -30, -365],
)
def test_negative_time_shocks(days):

    with pytest.raises(
        ValueError,
        match="Invalid time shock",
    ):
        stress_test(CALL, days_elapsed=days)


@pytest.mark.parametrize(
    "days",
    [366, 400, 730],
)
def test_time_shock_exceeds_maturity(days):

    with pytest.raises(
        ValueError,
        match="Time shock exceeds maturity",
    ):
        stress_test(CALL, days_elapsed=days)


@pytest.mark.parametrize(
    "shock",
    [-0.20, -0.21, -1.0],
)
def test_invalid_shocked_volatility(shock):

    with pytest.raises(
        ValueError,
        match="Shocked volatility",
    ):
        stress_test(CALL, vol_shock=shock)


# ==================================================
# 2. EXACT MATURITY REVALUATION
# ==================================================

@pytest.mark.parametrize(
    "kind, shock, expected",
    [
        ("call", 0.20, 20),
        ("call", -0.20, 0),
        ("call", 0.00, 0),
        ("put", -0.20, 20),
        ("put", 0.20, 0),
        ("put", 0.00, 0),
    ],
)
def test_stress_at_exact_maturity(
    kind, shock, expected
):

    result = stress_test(
        [(kind, 100, 1)],
        days_elapsed=365,
        spot_shock=shock,
    )

    assert result["Remaining Maturity"] == 0

    assert result["Stressed Value"] == pytest.approx(
        expected
    )


# ==================================================
# 3. EXTREME BUT VALID SHOCKS
# ==================================================

@pytest.mark.parametrize(
    "shock",
    [-0.999, -0.90, -0.50, 0, 0.50, 2.0],
)
def test_extreme_valid_stock_shocks(shock):

    result = stress_test(
        STOCK,
        spot_shock=shock,
    )

    assert result["Spot"] > 0

    assert result["PnL"] == pytest.approx(
        100 * shock
    )


@pytest.mark.parametrize(
    "shock",
    [-0.199, -0.10, 0, 0.50, 1.0],
)
def test_extreme_valid_volatility_shocks(shock):

    result = stress_test(
        CALL,
        vol_shock=shock,
    )

    assert result["Volatility"] > 0

    assert np.isfinite(result["Stressed Value"])

    assert result["Stressed Value"] >= 0


@pytest.mark.parametrize(
    "shock",
    [-0.20, -0.10, -0.05, 0, 0.10],
)
def test_negative_and_positive_interest_rates(shock):

    result = stress_test(
        CALL,
        rate_shock=shock,
    )

    assert result["Interest Rate"] == pytest.approx(
        0.05 + shock
    )

    assert np.isfinite(result["PnL"])


# ==================================================
# 4. INDEPENDENT PRICING BENCHMARK
# ==================================================

@pytest.mark.parametrize(
    "kind",
    ["call", "put"],
)
@pytest.mark.parametrize(
    "spot_shock, vol_shock, rate_shock, days",
    [
        (-0.20, 0.15, 0.01, 30),
        (0.15, -0.05, -0.02, 60),
        (0.00, 0.30, 0.00, 0),
        (-0.40, 0.50, -0.08, 180),
    ],
)
def test_combined_shock_pricing_benchmark(
    kind,
    spot_shock,
    vol_shock,
    rate_shock,
    days,
):

    result = stress_test(
        [(kind, 100, 1)],
        spot_shock=spot_shock,
        vol_shock=vol_shock,
        rate_shock=rate_shock,
        days_elapsed=days,
    )

    initial = black_scholes(
        100, 100, 1, 0.05, 0.20, kind
    )

    expected = black_scholes(
        100 * (1 + spot_shock),
        100,
        1 - days / 365,
        0.05 + rate_shock,
        0.20 + vol_shock,
        kind,
    )

    assert result["Initial Value"] == pytest.approx(
        initial
    )

    assert result["Stressed Value"] == pytest.approx(
        expected
    )

    assert result["PnL"] == pytest.approx(
        expected - initial
    )

    assert result["Loss"] == pytest.approx(
        initial - expected
    )


# ==================================================
# 5. SCENARIO ANALYSIS ERROR HANDLING
# ==================================================

def test_invalid_scenarios_are_preserved():

    result = run_scenario_analysis(
        CALL,
        sigma=0.05,
    )

    row = result.loc[
        result["Scenario"] == "Volatility Crush"
    ].iloc[0]

    assert np.isnan(row["PnL"])

    assert np.isnan(row["Stressed Value"])

    assert "Shocked volatility" in row["Status"]


def test_invalid_rally_volatility():

    result = run_scenario_analysis(
        CALL,
        sigma=0.05,
    )

    row = result.loc[
        result["Scenario"] == "Market Rally"
    ].iloc[0]

    assert row["Status"] != "Valid"

    assert np.isnan(row["PnL"])


def test_valid_scenarios_remain_available():

    result = run_scenario_analysis(
        CALL,
        sigma=0.05,
    )

    valid = result[result["Status"] == "Valid"]

    assert len(valid) > 0

    assert valid["PnL"].notna().all()


def test_scenario_count_with_invalid_shocks():

    result = run_scenario_analysis(
        CALL,
        sigma=0.05,
    )

    assert len(result) == len(
        predefined_scenarios()
    )


def test_invalid_market_scenario_parameters():

    result = run_scenario_analysis(
        CALL,
        S=0,
    )

    assert result["PnL"].isna().all()

    assert (
        result["Status"] != "Valid"
    ).all()


# ==================================================
# 6. STRESS MATRIX DEFAULT PARAMETERS
# ==================================================

def test_default_stress_matrix_dimensions():

    result = stress_matrix(STOCK)

    assert len(result) == 187

    assert result["Spot Shock (%)"].nunique() == 17

    assert result["Volatility Shock (pp)"].nunique() == 11


def test_default_spot_shocks_only():

    result = stress_matrix(
        STOCK,
        spot_shocks=None,
        vol_shocks=[0],
    )

    assert len(result) == 17


def test_default_volatility_shocks_only():

    result = stress_matrix(
        STOCK,
        spot_shocks=[0],
        vol_shocks=None,
    )

    assert len(result) == 11


# ==================================================
# 7. INVALID STRESS MATRIX CELLS
# ==================================================

def test_matrix_invalid_spot_cell():

    result = stress_matrix(
        CALL,
        spot_shocks=[-1.0, 0.0, 0.10],
        vol_shocks=[0.0],
    )

    invalid = result.loc[
        result["Spot Shock (%)"] == -100
    ]

    assert invalid["PnL"].isna().all()

    assert result["PnL"].notna().sum() == 2


def test_matrix_invalid_volatility_cell():

    result = stress_matrix(
        CALL,
        spot_shocks=[0],
        vol_shocks=[-0.30, 0, 0.10],
    )

    invalid = result.loc[
        result["Volatility Shock (pp)"] == -30
    ]

    assert invalid["PnL"].isna().all()

    assert result["PnL"].notna().sum() == 2


def test_matrix_mixed_valid_invalid_cells():

    result = stress_matrix(
        CALL,
        spot_shocks=[-1.0, 0, 0.10],
        vol_shocks=[-0.30, 0, 0.10],
    )

    assert len(result) == 9

    assert result["PnL"].notna().sum() == 4

    assert result["PnL"].isna().sum() == 5


def test_matrix_invalid_time_shock():

    result = stress_matrix(
        CALL,
        spot_shocks=[0, 0.10],
        vol_shocks=[0, 0.10],
        days_elapsed=400,
    )

    assert len(result) == 4

    assert result["PnL"].isna().all()


def test_matrix_matches_single_revaluation():

    result = stress_matrix(
        STRADDLE,
        spot_shocks=[-0.20, 0, 0.20],
        vol_shocks=[0, 0.10],
        rate_shock=0.01,
        days_elapsed=30,
    )

    for _, row in result.iterrows():

        expected = stress_test(
            STRADDLE,
            spot_shock=row["Spot Shock (%)"] / 100,
            vol_shock=row["Volatility Shock (pp)"] / 100,
            rate_shock=0.01,
            days_elapsed=30,
        )

        assert row["PnL"] == pytest.approx(
            expected["PnL"]
        )


# ==================================================
# 8. RISK ATTRIBUTION
# ==================================================

def test_zero_shock_attribution():

    result = stress_attribution(STRADDLE)

    assert len(result) == 5

    assert np.allclose(
        result["PnL Contribution"],
        0,
    )


def test_stock_has_no_nonlinear_interaction():

    result = stress_attribution(
        STOCK,
        spot_shock=-0.20,
        vol_shock=0.15,
        rate_shock=0.02,
        days_elapsed=30,
    )

    contributions = result.set_index(
        "Risk Factor"
    )["PnL Contribution"]

    assert contributions["Spot Effect"] == pytest.approx(
        -20
    )

    for factor in [
        "Volatility Effect",
        "Interest Rate Effect",
        "Time Decay Effect",
        "Interaction Effects",
    ]:

        assert contributions[factor] == pytest.approx(
            0,
            abs=1e-10,
        )


def test_nonlinear_option_interaction():

    result = stress_attribution(
        CALL,
        spot_shock=-0.20,
        vol_shock=0.15,
        rate_shock=0.02,
        days_elapsed=30,
    )

    interaction = result.loc[
        result["Risk Factor"] == "Interaction Effects",
        "PnL Contribution",
    ].iloc[0]

    assert abs(interaction) > 1e-8


@pytest.mark.parametrize(
    "strategy",
    [
        "Long Call",
        "Long Put",
        "Long Straddle",
        "Long Strangle",
        "Iron Condor",
        "Collar",
        "Covered Call",
        "Protective Put",
        "Bull Call Spread",
        "Bear Put Spread",
        "Long Butterfly",
        "Short Straddle",
        "Short Strangle",
        "Bullish Risk Reversal",
        "Bearish Risk Reversal",
    ],
)
def test_all_strategy_attribution_reconciliation(
    strategy
):

    legs = build_strategy(strategy, 100)

    shocks = {
        "spot_shock": -0.15,
        "vol_shock": 0.10,
        "rate_shock": 0.02,
        "days_elapsed": 30,
    }

    attribution = stress_attribution(
        legs,
        **shocks,
    )

    combined = stress_test(
        legs,
        **shocks,
    )

    assert attribution[
        "PnL Contribution"
    ].sum() == pytest.approx(
        combined["PnL"],
        abs=1e-9,
    )


# ==================================================
# 9. PORTFOLIO LINEARITY
# ==================================================

@pytest.mark.parametrize(
    "quantity",
    [1, 10, 100, -1, -10, -100],
)
def test_stress_quantity_scaling(quantity):

    base = stress_test(
        CALL,
        spot_shock=-0.15,
        vol_shock=0.10,
    )

    scaled = stress_test(
        [("call", 100, quantity)],
        spot_shock=-0.15,
        vol_shock=0.10,
    )

    assert scaled["PnL"] == pytest.approx(
        quantity * base["PnL"]
    )


def test_long_short_stress_symmetry():

    shocks = {
        "spot_shock": -0.20,
        "vol_shock": 0.15,
        "rate_shock": 0.01,
        "days_elapsed": 30,
    }

    long_result = stress_test(
        CALL,
        **shocks,
    )

    short_result = stress_test(
        SHORT_CALL,
        **shocks,
    )

    assert long_result["PnL"] == pytest.approx(
        -short_result["PnL"]
    )


def test_offsetting_portfolio_has_zero_pnl():

    legs = CALL + SHORT_CALL

    result = stress_test(
        legs,
        spot_shock=-0.40,
        vol_shock=0.50,
        rate_shock=0.02,
        days_elapsed=100,
    )

    assert result["Initial Value"] == pytest.approx(0)

    assert result["Stressed Value"] == pytest.approx(0)

    assert result["PnL"] == pytest.approx(0)
