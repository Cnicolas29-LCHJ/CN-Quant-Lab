# CN Quant Lab
# Advanced Portfolio Risk Validation

import numpy as np
import pytest

from scipy.stats import norm

from engines.pricing.black_scholes import black_scholes
from engines.risk.portfolio_risk import (
    portfolio_value,
    portfolio_delta,
    risk_statistics,
    parametric_var,
    monte_carlo_var,
    historical_var,
    generate_synthetic_returns,
)


STOCK = [("stock", 100, 1)]

RETURNS = np.array([
    -0.05, 0.02, -0.01,
    0.03, -0.04, 0.01
])


# ==========================================
# 01 - PORTFOLIO VALUATION
# ==========================================

@pytest.mark.parametrize("kind", ["call", "put"])
@pytest.mark.parametrize("quantity", [-10, -1, 1, 10])
@pytest.mark.parametrize("spot", [70, 100, 130])
def test_advanced_scalar_valuation(
    kind, quantity, spot
):
    result = portfolio_value(
        [(kind, 100, quantity)],
        spot, 1, 0.05, 0.20
    )

    expected = quantity * black_scholes(
        spot, 100, 1, 0.05, 0.20, kind
    )

    assert isinstance(result, float)
    assert result == pytest.approx(expected)


@pytest.mark.parametrize("kind", ["call", "put"])
@pytest.mark.parametrize("quantity", [-2, 1, 3])
def test_advanced_expiration_payoff(
    kind, quantity
):
    spots = np.array([50, 80, 100, 120, 150])

    result = portfolio_value(
        [(kind, 100, quantity)],
        spots, 0, 0.05, 0.20
    )

    if kind == "call":
        expected = quantity * np.maximum(
            spots - 100, 0
        )
    else:
        expected = quantity * np.maximum(
            100 - spots, 0
        )

    np.testing.assert_allclose(result, expected)


def test_advanced_mixed_portfolio():
    legs = [
        ("stock", 100, 2),
        ("call", 110, -3),
        ("put", 90, 4)
    ]

    expected = (
        200
        - 3 * black_scholes(
            100, 110, 1, 0.05, 0.20, "call"
        )
        + 4 * black_scholes(
            100, 90, 1, 0.05, 0.20, "put"
        )
    )

    result = portfolio_value(
        legs, 100, 1, 0.05, 0.20
    )

    assert result == pytest.approx(expected)


def test_advanced_empty_portfolio():
    assert portfolio_value(
        [], 100, 1, 0.05, 0.20
    ) == 0


def test_advanced_empty_vector_portfolio():
    result = portfolio_value(
        [], np.array([80, 100, 120]),
        1, 0.05, 0.20
    )

    np.testing.assert_array_equal(
        result, np.zeros(3)
    )


def test_advanced_invalid_valuation_instrument():
    with pytest.raises(
        ValueError, match="Invalid instrument"
    ):
        portfolio_value(
            [("invalid", 100, 1)],
            100, 1, 0.05, 0.20
        )


# ==========================================
# 02 - PORTFOLIO DELTA
# ==========================================

@pytest.mark.parametrize("kind", ["call", "put"])
@pytest.mark.parametrize("quantity", [-5, 1, 5])
@pytest.mark.parametrize("spot", [80, 100, 120])
def test_advanced_delta_finite_difference(
    kind, quantity, spot
):
    legs = [(kind, 100, quantity)]
    h = 0.0001

    numerical_delta = (
        portfolio_value(
            legs, spot + h, 1, 0.05, 0.20
        )
        - portfolio_value(
            legs, spot - h, 1, 0.05, 0.20
        )
    ) / (2 * h)

    analytical_delta = portfolio_delta(
        legs, spot, 1, 0.05, 0.20
    )

    assert analytical_delta == pytest.approx(
        numerical_delta, abs=1e-7
    )


@pytest.mark.parametrize("quantity", [-100, -1, 0, 1, 100])
def test_advanced_stock_delta(quantity):
    result = portfolio_delta(
        [("stock", 100, quantity)],
        100, 1, 0.05, 0.20
    )

    assert result == quantity


def test_advanced_invalid_delta_instrument():
    with pytest.raises(
        ValueError, match="Invalid instrument"
    ):
        portfolio_delta(
            [("invalid", 100, 1)],
            100, 1, 0.05, 0.20
        )


def test_advanced_empty_portfolio_delta():
    assert portfolio_delta(
        [], 100, 1, 0.05, 0.20
    ) == 0


# ==========================================
# 03 - EMPIRICAL RISK STATISTICS
# ==========================================

@pytest.mark.parametrize(
    "pnl, confidence, expected",
    [
        ([-10, -8, -6, -4], 0.50, 9.0),
        ([-10, -8, -6, -4], 0.75, 10.0),
        ([-10, -8, -6, -4], 0.875, 10.0),
        ([-10, -8, -6, -4], 0.625, 14 / 1.5),
        ([-10], 0.99, 10.0),
        ([0, 0, 0, 0], 0.99, 0.0),
        ([5, 5, 5, 5], 0.99, -5.0),
    ]
)
def test_advanced_exact_expected_shortfall(
    pnl, confidence, expected
):
    result = risk_statistics(pnl, confidence)

    assert result["Expected Shortfall"] == (
        pytest.approx(expected)
    )


@pytest.mark.parametrize(
    "confidence", [0.50, 0.75, 0.95, 0.99]
)
def test_advanced_var_quantile(confidence):
    pnl = np.array([-20, -10, -5, 0, 5, 10])

    result = risk_statistics(pnl, confidence)

    expected = np.quantile(-pnl, confidence)

    assert result["VaR"] == pytest.approx(expected)


def test_advanced_risk_statistics_exact_values():
    pnl = [-10, 0, 10, 20]

    result = risk_statistics(pnl, 0.75)

    assert result["Mean PnL"] == 5
    assert result["Worst PnL"] == -10
    assert result["Best PnL"] == 20
    assert result["Probability of Loss"] == 0.25
    assert result["Observations"] == 4

    assert result["PnL Volatility"] == pytest.approx(
        np.sqrt(125)
    )


def test_advanced_empty_pnl():
    with pytest.raises(
        ValueError, match="Empty P&L"
    ):
        risk_statistics([])


@pytest.mark.parametrize(
    "invalid", [np.nan, np.inf, -np.inf]
)
def test_advanced_nonfinite_pnl(invalid):
    with pytest.raises(
        ValueError, match="Invalid P&L"
    ):
        risk_statistics([1, 2, invalid])


@pytest.mark.parametrize(
    "confidence", [-1, 0, 1, 1.5, np.nan]
)
def test_advanced_invalid_risk_confidence(confidence):
    with pytest.raises(
        ValueError, match="Invalid confidence"
    ):
        risk_statistics([1, 2, 3], confidence)


# ==========================================
# 04 - PARAMETRIC VAR
# ==========================================

@pytest.mark.parametrize(
    "quantity", [-100, -1, 1, 100]
)
@pytest.mark.parametrize(
    "confidence", [0.95, 0.99, 0.999]
)
def test_advanced_parametric_exact_formula(
    quantity, confidence
):
    result = parametric_var(
        [("stock", 100, quantity)],
        confidence=confidence,
        horizon_days=10
    )

    std = (
        abs(quantity)
        * 100
        * 0.20
        * np.sqrt(10 / 252)
    )

    z = norm.ppf(confidence)

    assert result["VaR"] == pytest.approx(
        z * std
    )

    assert result["Expected Shortfall"] == (
        pytest.approx(
            std * norm.pdf(z) / (1 - confidence)
        )
    )

    assert result["Portfolio Delta"] == quantity

    assert result["Dollar Delta"] == (
        quantity * 100
    )


def test_advanced_delta_neutral_var():
    legs = [
        ("stock", 100, 10),
        ("stock", 100, -10)
    ]

    result = parametric_var(legs)

    assert result["VaR"] == 0
    assert result["Expected Shortfall"] == 0


def test_advanced_parametric_horizon_scaling():
    one_day = parametric_var(
        STOCK, horizon_days=1
    )

    four_days = parametric_var(
        STOCK, horizon_days=4
    )

    assert four_days["VaR"] == pytest.approx(
        2 * one_day["VaR"]
    )


@pytest.mark.parametrize(
    "parameter", ["S", "T", "sigma", "trading_days"]
)
@pytest.mark.parametrize("value", [0, -1])
def test_advanced_parametric_invalid_market(
    parameter, value
):
    with pytest.raises(
        ValueError, match="Invalid market parameters"
    ):
        parametric_var(
            STOCK, **{parameter: value}
        )


@pytest.mark.parametrize(
    "confidence", [0, 1, -0.1, 1.1]
)
def test_advanced_parametric_invalid_confidence(
    confidence
):
    with pytest.raises(
        ValueError, match="Invalid confidence"
    ):
        parametric_var(
            STOCK, confidence=confidence
        )


@pytest.mark.parametrize(
    "horizon", [-1, 0, 253]
)
def test_advanced_parametric_invalid_horizon(
    horizon
):
    with pytest.raises(
        ValueError, match="Risk horizon"
    ):
        parametric_var(
            STOCK, horizon_days=horizon
        )


# ==========================================
# 05 - MONTE CARLO VAR
# ==========================================

@pytest.mark.parametrize(
    "quantity", [-10, 1, 10]
)
def test_advanced_mc_stock_revaluation(quantity):
    result = monte_carlo_var(
        [("stock", 100, quantity)],
        n_simulations=1000,
        seed=42
    )

    expected = quantity * (
        result["future_spots"] - 100
    )

    np.testing.assert_allclose(
        result["pnl"], expected
    )


@pytest.mark.parametrize("kind", ["call", "put"])
def test_advanced_mc_at_expiration(kind):
    result = monte_carlo_var(
        [(kind, 100, 1)],
        T=1,
        horizon_days=252,
        n_simulations=1000,
        seed=42
    )

    spots = result["future_spots"]

    if kind == "call":
        payoff = np.maximum(spots - 100, 0)
    else:
        payoff = np.maximum(100 - spots, 0)

    premium = black_scholes(
        100, 100, 1, 0.05, 0.20, kind
    )

    np.testing.assert_allclose(
        result["pnl"], payoff - premium
    )


def test_advanced_mc_single_simulation():
    result = monte_carlo_var(
        STOCK,
        n_simulations=1,
        seed=42
    )

    assert len(result["pnl"]) == 1

    assert result["statistics"]["VaR"] == (
        pytest.approx(-result["pnl"][0])
    )

    assert result["statistics"]["Expected Shortfall"] == (
        pytest.approx(-result["pnl"][0])
    )


def test_advanced_mc_physical_drift():
    low = monte_carlo_var(
        STOCK, mu=0.0,
        n_simulations=1000, seed=42
    )

    high = monte_carlo_var(
        STOCK, mu=0.10,
        n_simulations=1000, seed=42
    )

    assert np.all(
        high["future_spots"] > low["future_spots"]
    )


@pytest.mark.parametrize(
    "parameter", ["S", "T", "sigma", "trading_days"]
)
@pytest.mark.parametrize("value", [0, -1])
def test_advanced_mc_invalid_market(
    parameter, value
):
    with pytest.raises(
        ValueError, match="Invalid market parameters"
    ):
        monte_carlo_var(
            STOCK, **{parameter: value}
        )


@pytest.mark.parametrize("count", [0, -1, -100])
def test_advanced_mc_invalid_simulation_count(count):
    with pytest.raises(
        ValueError, match="Invalid simulation count"
    ):
        monte_carlo_var(
            STOCK, n_simulations=count
        )


@pytest.mark.parametrize("horizon", [-1, 0, 253])
def test_advanced_mc_invalid_horizon(horizon):
    with pytest.raises(
        ValueError, match="Risk horizon"
    ):
        monte_carlo_var(
            STOCK, horizon_days=horizon
        )


# ==========================================
# 06 - HISTORICAL VAR
# ==========================================

@pytest.mark.parametrize("quantity", [-10, 1, 10])
def test_advanced_historical_stock_pnl(quantity):
    result = historical_var(
        [("stock", 100, quantity)],
        RETURNS
    )

    np.testing.assert_allclose(
        result["pnl"],
        quantity * 100 * RETURNS
    )


@pytest.mark.parametrize("horizon", [1, 2, 3, 6])
def test_advanced_historical_compounding(horizon):
    result = historical_var(
        STOCK, RETURNS,
        horizon_days=horizon
    )

    expected = np.array([
        100 * np.prod(
            1 + RETURNS[i:i + horizon]
        )
        for i in range(
            len(RETURNS) - horizon + 1
        )
    ])

    np.testing.assert_allclose(
        result["future_spots"], expected
    )

    assert len(result["pnl"]) == (
        len(RETURNS) - horizon + 1
    )


@pytest.mark.parametrize("kind", ["call", "put"])
def test_advanced_historical_at_expiration(kind):
    maturity = 1 / 252

    result = historical_var(
        [(kind, 100, 1)],
        RETURNS,
        T=maturity,
        horizon_days=1
    )

    spots = 100 * (1 + RETURNS)

    if kind == "call":
        payoff = np.maximum(spots - 100, 0)
    else:
        payoff = np.maximum(100 - spots, 0)

    premium = black_scholes(
        100, 100, maturity,
        0.05, 0.20, kind
    )

    np.testing.assert_allclose(
        result["pnl"], payoff - premium,
        atol=1e-10
    )


@pytest.mark.parametrize(
    "parameter", ["S", "T", "sigma", "trading_days"]
)
@pytest.mark.parametrize("value", [0, -1])
def test_advanced_historical_invalid_market(
    parameter, value
):
    with pytest.raises(
        ValueError, match="Invalid market parameters"
    ):
        historical_var(
            STOCK, RETURNS,
            **{parameter: value}
        )


@pytest.mark.parametrize("horizon", [-5, -1, 0])
def test_advanced_historical_invalid_horizon(horizon):
    with pytest.raises(
        ValueError, match="Invalid risk horizon"
    ):
        historical_var(
            STOCK, RETURNS,
            horizon_days=horizon
        )


@pytest.mark.parametrize("horizon", [1.5, 2.5, 3.9])
def test_advanced_historical_fractional_horizon(
    horizon
):
    with pytest.raises(
        ValueError, match="whole number"
    ):
        historical_var(
            STOCK, RETURNS,
            horizon_days=horizon
        )


@pytest.mark.parametrize(
    "invalid", [np.nan, np.inf, -np.inf]
)
def test_advanced_historical_nonfinite_returns(
    invalid
):
    with pytest.raises(
        ValueError, match="Invalid historical returns"
    ):
        historical_var(
            STOCK, [0.01, invalid, -0.01]
        )


@pytest.mark.parametrize(
    "invalid", [-1, -1.01, -2]
)
def test_advanced_historical_invalid_returns(invalid):
    with pytest.raises(
        ValueError, match="Returns must exceed"
    ):
        historical_var(
            STOCK, [0.01, invalid, 0.02]
        )


def test_advanced_historical_insufficient_data():
    with pytest.raises(
        ValueError, match="Insufficient historical data"
    ):
        historical_var(
            STOCK, [0.01],
            horizon_days=5
        )


def test_advanced_historical_empty_data():
    with pytest.raises(
        ValueError, match="Insufficient historical data"
    ):
        historical_var(STOCK, [])


def test_advanced_historical_horizon_exceeds_maturity():
    with pytest.raises(
        ValueError, match="Risk horizon exceeds maturity"
    ):
        historical_var(
            STOCK,
            np.zeros(300),
            T=1,
            horizon_days=253
        )


# ==========================================
# 07 - SYNTHETIC RETURN GENERATION
# ==========================================

@pytest.mark.parametrize(
    "n_days", [1, 10, 252, 2500]
)
def test_advanced_synthetic_return_shape(n_days):
    result = generate_synthetic_returns(
        n_days=n_days
    )

    assert result.shape == (n_days,)
    assert np.isfinite(result).all()
    assert np.all(result > -1)


def test_advanced_synthetic_reproducibility():
    first = generate_synthetic_returns(seed=42)
    second = generate_synthetic_returns(seed=42)

    np.testing.assert_array_equal(first, second)


def test_advanced_synthetic_seed_difference():
    first = generate_synthetic_returns(seed=42)
    second = generate_synthetic_returns(seed=43)

    assert not np.array_equal(first, second)


@pytest.mark.parametrize("mu", [-0.10, 0, 0.10])
def test_advanced_synthetic_zero_volatility(mu):
    result = generate_synthetic_returns(
        n_days=100,
        sigma=0,
        mu=mu
    )

    expected = np.expm1(mu / 252)

    np.testing.assert_allclose(
        result, expected
    )


def test_advanced_synthetic_annualized_volatility():
    returns = generate_synthetic_returns(
        n_days=100000,
        sigma=0.30,
        seed=42
    )

    log_returns = np.log1p(returns)

    annualized_volatility = (
        np.std(log_returns) * np.sqrt(252)
    )

    assert annualized_volatility == pytest.approx(
        0.30, rel=0.02
    )


# ==========================================
# 08 - CROSS-MODEL CONSISTENCY
# ==========================================

def test_advanced_parametric_vs_monte_carlo():
    parametric = parametric_var(
        STOCK,
        confidence=0.99,
        horizon_days=1
    )

    simulation = monte_carlo_var(
        STOCK,
        confidence=0.99,
        horizon_days=1,
        n_simulations=200000,
        seed=42
    )

    assert simulation["statistics"]["VaR"] == (
        pytest.approx(
            parametric["VaR"], rel=0.06
        )
    )


@pytest.mark.parametrize(
    "confidence", [0.95, 0.99, 0.999]
)
def test_advanced_cross_model_expected_shortfall(
    confidence
):
    parametric = parametric_var(
        STOCK, confidence=confidence
    )

    simulation = monte_carlo_var(
        STOCK,
        confidence=confidence,
        n_simulations=10000
    )["statistics"]

    historical = historical_var(
        STOCK,
        generate_synthetic_returns(),
        confidence=confidence
    )["statistics"]

    for result in [
        parametric, simulation, historical
    ]:
        assert result["Expected Shortfall"] >= (
            result["VaR"] - 1e-10
        )