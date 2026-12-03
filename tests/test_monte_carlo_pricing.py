
import numpy as np
import pytest

from engines.pricing.monte_carlo import monte_carlo_price
from engines.pricing.black_scholes import black_scholes


# ==========================================
# BASE MARKET PARAMETERS
# ==========================================

BASE = {
    "S": 100,
    "K": 100,
    "T": 1,
    "r": 0.05,
    "sigma": 0.20
}


@pytest.fixture(scope="module", params=["call", "put"])
def mc_result(request):

    kind = request.param

    result = monte_carlo_price(
        **BASE,
        option_type=kind,
        n_simulations=100_000,
        seed=42
    )

    return kind, result


# ==========================================
# OUTPUT STRUCTURE
# ==========================================

def test_mc_output_structure(mc_result):

    kind, result = mc_result

    assert set(result) == {
        "price",
        "standard_error",
        "ci_lower",
        "ci_upper",
        "terminal_prices",
        "discounted_payoffs"
    }


def test_mc_simulation_dimensions(mc_result):

    kind, result = mc_result

    assert result["terminal_prices"].shape == (100_000,)
    assert result["discounted_payoffs"].shape == (100_000,)


def test_mc_finite_values(mc_result):

    kind, result = mc_result

    assert np.isfinite(result["price"])
    assert np.isfinite(result["standard_error"])

    assert np.isfinite(
        result["terminal_prices"]
    ).all()

    assert np.isfinite(
        result["discounted_payoffs"]
    ).all()


def test_mc_positive_terminal_prices(mc_result):

    kind, result = mc_result

    assert np.all(
        result["terminal_prices"] > 0
    )


def test_mc_nonnegative_payoffs(mc_result):

    kind, result = mc_result

    assert result["price"] >= 0

    assert np.all(
        result["discounted_payoffs"] >= 0
    )


# ==========================================
# TERMINAL ASSET DISTRIBUTION
# ==========================================

def test_mc_terminal_price_formula():

    n = 1000
    seed = 42

    result = monte_carlo_price(
        **BASE,
        n_simulations=n,
        seed=seed
    )

    rng = np.random.default_rng(seed)
    z = rng.standard_normal(n)

    expected = 100 * np.exp(
        (0.05 - 0.5 * 0.20**2)
        + 0.20 * z
    )

    np.testing.assert_allclose(
        result["terminal_prices"],
        expected
    )


def test_mc_risk_neutral_expectation(mc_result):

    kind, result = mc_result

    terminal = result["terminal_prices"]

    expected = 100 * np.exp(0.05)

    standard_error = (
        terminal.std(ddof=1)
        / np.sqrt(len(terminal))
    )

    assert abs(
        terminal.mean() - expected
    ) < 4 * standard_error


def test_mc_log_return_mean(mc_result):

    kind, result = mc_result

    log_returns = np.log(
        result["terminal_prices"] / 100
    )

    expected = 0.05 - 0.5 * 0.20**2

    assert log_returns.mean() == pytest.approx(
        expected, abs=0.003
    )


def test_mc_log_return_variance(mc_result):

    kind, result = mc_result

    log_returns = np.log(
        result["terminal_prices"] / 100
    )

    assert log_returns.var(ddof=1) == pytest.approx(
        0.20**2, rel=0.03
    )


# ==========================================
# PAYOFF AND DISCOUNTING
# ==========================================

def test_mc_discounted_payoff(mc_result):

    kind, result = mc_result

    terminal = result["terminal_prices"]

    if kind == "call":

        payoff = np.maximum(
            terminal - 100, 0
        )

    else:

        payoff = np.maximum(
            100 - terminal, 0
        )

    expected = np.exp(-0.05) * payoff

    np.testing.assert_allclose(
        result["discounted_payoffs"],
        expected
    )


def test_mc_price_is_discounted_mean(mc_result):

    kind, result = mc_result

    expected = np.mean(
        result["discounted_payoffs"]
    )

    assert result["price"] == pytest.approx(
        expected
    )


# ==========================================
# STATISTICAL UNCERTAINTY
# ==========================================

def test_mc_standard_error(mc_result):

    kind, result = mc_result

    payoffs = result["discounted_payoffs"]

    expected = (
        np.std(payoffs, ddof=1)
        / np.sqrt(len(payoffs))
    )

    assert result["standard_error"] == pytest.approx(
        expected
    )


def test_mc_positive_standard_error(mc_result):

    kind, result = mc_result

    assert result["standard_error"] > 0


def test_mc_confidence_interval(mc_result):

    kind, result = mc_result

    price = result["price"]
    se = result["standard_error"]

    assert result["ci_lower"] == pytest.approx(
        price - 1.96 * se
    )

    assert result["ci_upper"] == pytest.approx(
        price + 1.96 * se
    )


def test_mc_confidence_interval_width(mc_result):

    kind, result = mc_result

    width = (
        result["ci_upper"]
        - result["ci_lower"]
    )

    assert width == pytest.approx(
        3.92 * result["standard_error"]
    )


# ==========================================
# BLACK-SCHOLES BENCHMARK
# ==========================================

@pytest.mark.parametrize("kind", ["call", "put"])
@pytest.mark.parametrize("strike", [80, 100, 120])
@pytest.mark.parametrize("maturity", [0.25, 1, 2])
def test_mc_black_scholes_benchmark(
    kind, strike, maturity
):

    result = monte_carlo_price(
        S=100,
        K=strike,
        T=maturity,
        r=0.05,
        sigma=0.20,
        option_type=kind,
        n_simulations=200_000,
        seed=42
    )

    benchmark = black_scholes(
        100, strike, maturity,
        0.05, 0.20, kind
    )

    error = abs(
        result["price"] - benchmark
    )

    assert error <= (
        5 * result["standard_error"] + 1e-10
    )


# ==========================================
# PUT-CALL PARITY
# ==========================================

def test_mc_pathwise_put_call_parity():

    call = monte_carlo_price(
        **BASE,
        option_type="call",
        seed=42
    )

    put = monte_carlo_price(
        **BASE,
        option_type="put",
        seed=42
    )

    terminal = call["terminal_prices"]

    expected = np.exp(-0.05) * (
        terminal - 100
    )

    actual = (
        call["discounted_payoffs"]
        - put["discounted_payoffs"]
    )

    np.testing.assert_allclose(
        actual,
        expected,
        atol=1e-12
    )


def test_mc_statistical_put_call_parity():

    call = monte_carlo_price(
        **BASE,
        option_type="call",
        seed=42
    )

    put = monte_carlo_price(
        **BASE,
        option_type="put",
        seed=42
    )

    difference = (
        call["discounted_payoffs"]
        - put["discounted_payoffs"]
    )

    expected = (
        100 - 100 * np.exp(-0.05)
    )

    se = (
        difference.std(ddof=1)
        / np.sqrt(len(difference))
    )

    assert abs(
        difference.mean() - expected
    ) < 4 * se


# ==========================================
# CONVERGENCE
# ==========================================

@pytest.mark.parametrize("kind", ["call", "put"])
def test_mc_standard_error_convergence(kind):

    small = monte_carlo_price(
        **BASE,
        option_type=kind,
        n_simulations=10_000,
        seed=42
    )

    large = monte_carlo_price(
        **BASE,
        option_type=kind,
        n_simulations=160_000,
        seed=42
    )

    ratio = (
        small["standard_error"]
        / large["standard_error"]
    )

    assert ratio == pytest.approx(
        4, rel=0.15
    )


# ==========================================
# FINANCIAL MONOTONICITY
# ==========================================

def test_mc_call_increases_with_spot():

    low = monte_carlo_price(
        **{**BASE, "S": 90},
        option_type="call"
    )

    high = monte_carlo_price(
        **{**BASE, "S": 110},
        option_type="call"
    )

    assert high["price"] > low["price"]


def test_mc_put_decreases_with_spot():

    low = monte_carlo_price(
        **{**BASE, "S": 90},
        option_type="put"
    )

    high = monte_carlo_price(
        **{**BASE, "S": 110},
        option_type="put"
    )

    assert high["price"] < low["price"]


def test_mc_call_decreases_with_strike():

    low = monte_carlo_price(
        **{**BASE, "K": 90},
        option_type="call"
    )

    high = monte_carlo_price(
        **{**BASE, "K": 110},
        option_type="call"
    )

    assert high["price"] < low["price"]


def test_mc_put_increases_with_strike():

    low = monte_carlo_price(
        **{**BASE, "K": 90},
        option_type="put"
    )

    high = monte_carlo_price(
        **{**BASE, "K": 110},
        option_type="put"
    )

    assert high["price"] > low["price"]


@pytest.mark.parametrize("kind", ["call", "put"])
def test_mc_positive_vega(kind):

    low = monte_carlo_price(
        **{**BASE, "sigma": 0.10},
        option_type=kind
    )

    high = monte_carlo_price(
        **{**BASE, "sigma": 0.40},
        option_type=kind
    )

    assert high["price"] > low["price"]


# ==========================================
# REPRODUCIBILITY
# ==========================================

@pytest.mark.parametrize("kind", ["call", "put"])
def test_mc_same_seed(kind):

    first = monte_carlo_price(
        **BASE,
        option_type=kind,
        seed=123
    )

    second = monte_carlo_price(
        **BASE,
        option_type=kind,
        seed=123
    )

    np.testing.assert_array_equal(
        first["terminal_prices"],
        second["terminal_prices"]
    )

    assert first["price"] == second["price"]


def test_mc_different_seeds():

    first = monte_carlo_price(
        **BASE, seed=42
    )

    second = monte_carlo_price(
        **BASE, seed=123
    )

    assert not np.array_equal(
        first["terminal_prices"],
        second["terminal_prices"]
    )


# ==========================================
# BOUNDARY CONDITIONS
# ==========================================

def test_mc_minimum_simulations():

    result = monte_carlo_price(
        **BASE,
        n_simulations=2
    )

    assert len(result["terminal_prices"]) == 2

    assert np.isfinite(
        result["standard_error"]
    )


@pytest.mark.parametrize("kind", ["call", "put"])
def test_mc_near_zero_volatility(kind):

    result = monte_carlo_price(
        **{**BASE, "sigma": 1e-8},
        option_type=kind,
        n_simulations=10_000
    )

    forward = 100 * np.exp(0.05)

    if kind == "call":

        expected = np.exp(-0.05) * max(
            forward - 100, 0
        )

    else:

        expected = np.exp(-0.05) * max(
            100 - forward, 0
        )

    assert result["price"] == pytest.approx(
        expected, abs=1e-6
    )


# ==========================================
# INVALID INPUTS
# ==========================================

@pytest.mark.parametrize(
    "parameter, value",
    [
        ("S", 0),
        ("S", -100),
        ("K", 0),
        ("K", -100),
        ("T", 0),
        ("T", -1),
        ("sigma", 0),
        ("sigma", -0.20)
    ]
)
def test_mc_invalid_market_parameters(
    parameter, value
):

    parameters = {
        **BASE,
        parameter: value
    }

    with pytest.raises(ValueError):

        monte_carlo_price(**parameters)


@pytest.mark.parametrize(
    "n_simulations",
    [-10, 0, 1]
)
def test_mc_invalid_simulation_count(
    n_simulations
):

    with pytest.raises(ValueError):

        monte_carlo_price(
            **BASE,
            n_simulations=n_simulations
        )


@pytest.mark.parametrize(
    "kind",
    ["stock", "invalid", "CALL", ""]
)
def test_mc_invalid_option_type(kind):

    with pytest.raises(ValueError):

        monte_carlo_price(
            **BASE,
            option_type=kind
        )
