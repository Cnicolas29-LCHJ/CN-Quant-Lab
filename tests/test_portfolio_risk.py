
import numpy as np
import pytest

from scipy.stats import norm

from engines.pricing.black_scholes import black_scholes

from engines.trading.option_strategies import build_strategy

from engines.risk.portfolio_risk import (
    portfolio_value,
    parametric_var,
    monte_carlo_var,
    historical_var,
    generate_synthetic_returns,
    risk_statistics
)


# ==========================================
# SHARED PARAMETERS
# ==========================================

S = 100
T = 1
r = 0.05
sigma = 0.20

STOCK = [("stock", 100, 100)]

CONFIDENCE_LEVELS = [0.95, 0.99, 0.999]


@pytest.fixture(scope="module")
def returns():

    return generate_synthetic_returns(
        n_days=2500,
        sigma=0.20,
        seed=42
    )


@pytest.fixture(scope="module")
def risk_results(returns):

    results = {}

    for confidence in CONFIDENCE_LEVELS:

        results[confidence] = {

            "Parametric": parametric_var(
                STOCK,
                confidence=confidence
            ),

            "Monte Carlo": monte_carlo_var(
                STOCK,
                confidence=confidence,
                seed=42
            )["statistics"],

            "Historical": historical_var(
                STOCK,
                returns,
                confidence=confidence
            )["statistics"]
        }

    return results


# ==========================================
# PORTFOLIO VALUATION
# ==========================================

@pytest.mark.parametrize("kind", ["call", "put"])
def test_option_valuation(kind):

    calculated = portfolio_value(
        [(kind, 100, 1)],
        S, T, r, sigma
    )

    theoretical = black_scholes(
        S, 100, T, r, sigma, kind
    )

    assert calculated == pytest.approx(
        theoretical, abs=1e-8
    )


def test_stock_valuation():

    value = portfolio_value(
        STOCK, S, T, r, sigma
    )

    assert value == pytest.approx(10000)


def test_vectorised_stock_valuation():

    spots = np.array([80, 100, 120])

    values = portfolio_value(
        STOCK, spots, T, r, sigma
    )

    assert np.allclose(
        values,
        [8000, 10000, 12000]
    )


def test_portfolio_linearity():

    single = portfolio_value(
        [("call", 100, 1)],
        S, T, r, sigma
    )

    multiple = portfolio_value(
        [("call", 100, 10)],
        S, T, r, sigma
    )

    assert multiple == pytest.approx(
        single * 10
    )


def test_offsetting_positions():

    legs = [
        ("call", 100, 10),
        ("call", 100, -10)
    ]

    value = portfolio_value(
        legs, S, T, r, sigma
    )

    assert value == pytest.approx(
        0, abs=1e-8
    )


# ==========================================
# PARAMETRIC VAR
# ==========================================

@pytest.mark.parametrize(
    "confidence", CONFIDENCE_LEVELS
)
def test_parametric_var_formula(confidence):

    result = parametric_var(
        STOCK,
        confidence=confidence,
        horizon_days=1
    )

    expected = (
        10000
        * sigma
        / np.sqrt(252)
        * norm.ppf(confidence)
    )

    assert result["VaR"] == pytest.approx(
        expected, rel=1e-8
    )


@pytest.mark.parametrize(
    "confidence", CONFIDENCE_LEVELS
)
def test_parametric_es_formula(confidence):

    result = parametric_var(
        STOCK,
        confidence=confidence,
        horizon_days=1
    )

    z = norm.ppf(confidence)

    expected = (
        10000
        * sigma
        / np.sqrt(252)
        * norm.pdf(z)
        / (1 - confidence)
    )

    assert result["Expected Shortfall"] == pytest.approx(
        expected, rel=1e-8
    )


def test_parametric_horizon_scaling():

    one_day = parametric_var(
        STOCK,
        horizon_days=1
    )

    ten_days = parametric_var(
        STOCK,
        horizon_days=10
    )

    assert ten_days["VaR"] == pytest.approx(
        one_day["VaR"] * np.sqrt(10)
    )


def test_parametric_position_scaling():

    original = parametric_var(STOCK)

    doubled = parametric_var(
        [("stock", 100, 200)]
    )

    assert doubled["VaR"] == pytest.approx(
        2 * original["VaR"]
    )

    assert doubled["Expected Shortfall"] == pytest.approx(
        2 * original["Expected Shortfall"]
    )


# ==========================================
# EXPECTED SHORTFALL CONSISTENCY
# ==========================================

@pytest.mark.parametrize(
    "method",
    ["Parametric", "Monte Carlo", "Historical"]
)
@pytest.mark.parametrize(
    "confidence", CONFIDENCE_LEVELS
)
def test_es_exceeds_var(
    risk_results, method, confidence
):

    result = risk_results[confidence][method]

    assert (
        result["Expected Shortfall"]
        >= result["VaR"] - 1e-8
    )


@pytest.mark.parametrize(
    "method",
    ["Parametric", "Monte Carlo", "Historical"]
)
def test_confidence_monotonicity(
    risk_results, method
):

    var95 = risk_results[0.95][method]["VaR"]
    var99 = risk_results[0.99][method]["VaR"]
    var999 = risk_results[0.999][method]["VaR"]

    assert var95 <= var99 <= var999


# ==========================================
# MONTE CARLO VAR
# ==========================================

def test_monte_carlo_reproducibility():

    first = monte_carlo_var(STOCK, seed=42)
    second = monte_carlo_var(STOCK, seed=42)

    assert np.array_equal(
        first["pnl"],
        second["pnl"]
    )


def test_monte_carlo_different_seeds():

    first = monte_carlo_var(STOCK, seed=42)
    second = monte_carlo_var(STOCK, seed=123)

    assert not np.array_equal(
        first["pnl"],
        second["pnl"]
    )


def test_monte_carlo_finite_values():

    result = monte_carlo_var(STOCK, seed=42)

    assert np.isfinite(result["pnl"]).all()


def test_monte_carlo_positive_spots():

    result = monte_carlo_var(STOCK, seed=42)

    assert (result["future_spots"] > 0).all()


def test_monte_carlo_pnl_reconciliation():

    result = monte_carlo_var(STOCK, seed=42)

    expected = (
        result["future_spots"] * 100
        - result["initial_value"]
    )

    assert np.allclose(
        result["pnl"], expected
    )


# ==========================================
# HISTORICAL VAR
# ==========================================

def test_historical_pnl():

    daily_returns = np.array([
        -0.05, -0.02, 0,
        0.02, 0.05
    ])

    result = historical_var(
        STOCK,
        daily_returns,
        horizon_days=1,
        confidence=0.80
    )

    expected = 10000 * daily_returns

    assert np.allclose(
        result["pnl"], expected
    )


def test_historical_quantile():

    daily_returns = np.linspace(
        -0.10, 0.10, 1001
    )

    result = historical_var(
        STOCK,
        daily_returns,
        confidence=0.95
    )

    expected = -np.quantile(
        daily_returns * 10000,
        0.05
    )

    assert result["statistics"]["VaR"] == pytest.approx(
        expected, abs=1e-8
    )


def test_historical_horizon_aggregation():

    daily_returns = np.array([
        0.10, -0.10, 0.05
    ])

    result = historical_var(
        STOCK,
        daily_returns,
        horizon_days=2,
        confidence=0.95
    )

    expected_spots = np.array([
        100 * 1.10 * 0.90,
        100 * 0.90 * 1.05
    ])

    assert np.allclose(
        result["future_spots"],
        expected_spots
    )


def test_historical_observation_count(returns):

    result = historical_var(
        STOCK,
        returns,
        horizon_days=10
    )

    assert len(result["pnl"]) == len(returns) - 9


def test_historical_zero_returns():

    result = historical_var(
        STOCK,
        np.zeros(100)
    )

    assert np.allclose(
        result["pnl"], 0
    )


# ==========================================
# SYNTHETIC DATA VALIDATION
# ==========================================

def test_synthetic_returns_length(returns):

    assert len(returns) == 2500


def test_synthetic_returns_finite(returns):

    assert np.isfinite(returns).all()


def test_synthetic_returns_bounds(returns):

    assert (returns > -1).all()


def test_synthetic_returns_reproducibility():

    first = generate_synthetic_returns(seed=42)
    second = generate_synthetic_returns(seed=42)

    assert np.array_equal(first, second)


def test_synthetic_annualised_volatility():

    data = generate_synthetic_returns(
        n_days=50000,
        sigma=0.20,
        seed=42
    )

    realised = (
        np.std(np.log1p(data), ddof=1)
        * np.sqrt(252)
    )

    assert realised == pytest.approx(
        0.20, rel=0.03
    )


# ==========================================
# INVALID INPUTS
# ==========================================

@pytest.mark.parametrize(
    "invalid_returns",
    [
        [-1, 0.02],
        [-1.5, 0.01],
        [np.nan, 0.02],
        [np.inf, 0.02]
    ]
)
def test_invalid_historical_returns(
    invalid_returns
):

    with pytest.raises(ValueError):

        historical_var(
            STOCK,
            invalid_returns
        )


@pytest.mark.parametrize(
    "horizon", [0, -1, 1.5]
)
def test_invalid_horizon(returns, horizon):

    with pytest.raises(ValueError):

        historical_var(
            STOCK,
            returns,
            horizon_days=horizon
        )


def test_insufficient_historical_data():

    with pytest.raises(ValueError):

        historical_var(
            STOCK,
            [0.01, 0.02],
            horizon_days=10
        )


def test_horizon_exceeds_maturity(returns):

    with pytest.raises(ValueError):

        historical_var(
            STOCK,
            returns,
            T=0.01,
            horizon_days=10
        )


# ==========================================
# OPTIONS PORTFOLIO RISK
# ==========================================

@pytest.mark.parametrize(
    "strategy",
    [
        "Long Straddle",
        "Long Strangle",
        "Bull Call Spread",
        "Bear Put Spread",
        "Iron Condor",
        "Collar",
        "Bullish Risk Reversal"
    ]
)
def test_options_portfolio_risk(
    strategy, returns
):

    legs = build_strategy(
        strategy, 100, 0.10
    )

    results = [

        parametric_var(legs),

        monte_carlo_var(
            legs, seed=42
        )["statistics"],

        historical_var(
            legs, returns
        )["statistics"]
    ]

    for result in results:

        assert np.isfinite(result["VaR"])

        assert np.isfinite(
            result["Expected Shortfall"]
        )

        assert (
            result["Expected Shortfall"]
            >= result["VaR"] - 1e-8
        )
