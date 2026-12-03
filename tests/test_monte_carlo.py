import numpy as np
import pytest

from engines.pricing.black_scholes import black_scholes
from engines.pricing.monte_carlo import simulate_paths


# ==========================================
# SIMULATION PARAMETERS
# ==========================================

S = 100
K = 100
T = 1
r = 0.05
sigma = 0.20


def generate_paths(n_paths=10000, seed=42):

    return simulate_paths(
        S, T, r, sigma,
        n_paths=n_paths,
        n_steps=50,
        seed=seed
    )


# ==========================================
# PATH INTEGRITY
# ==========================================

def test_path_dimensions():

    time, paths = generate_paths(1000)

    assert paths.shape == (51, 1000)
    assert len(time) == 51


def test_initial_spot():

    time, paths = generate_paths()

    assert np.allclose(paths[0], S)


def test_positive_asset_prices():

    time, paths = generate_paths()

    assert np.all(paths > 0)


def test_finite_values():

    time, paths = generate_paths()

    assert np.all(np.isfinite(paths))


def test_time_grid():

    time, paths = generate_paths()

    assert time[0] == pytest.approx(0)
    assert time[-1] == pytest.approx(T)
    assert np.all(np.diff(time) > 0)


# ==========================================
# REPRODUCIBILITY
# ==========================================

def test_same_seed():

    _, paths1 = generate_paths(seed=42)
    _, paths2 = generate_paths(seed=42)

    assert np.array_equal(paths1, paths2)


def test_different_seeds():

    _, paths1 = generate_paths(seed=42)
    _, paths2 = generate_paths(seed=123)

    assert not np.array_equal(paths1, paths2)


# ==========================================
# STOCHASTIC PROCESS VALIDATION
# ==========================================

def test_risk_neutral_expectation():

    _, paths = generate_paths(50000)

    terminal = paths[-1]

    theoretical_mean = S * np.exp(r * T)

    empirical_mean = np.mean(terminal)

    standard_error = (
        np.std(terminal, ddof=1)
        / np.sqrt(len(terminal))
    )

    assert abs(
        empirical_mean - theoretical_mean
    ) < 4 * standard_error


def test_log_return_mean():

    _, paths = generate_paths(50000)

    log_returns = np.log(paths[-1] / S)

    theoretical = (
        r - 0.5 * sigma**2
    ) * T

    standard_error = (
        sigma * np.sqrt(T)
        / np.sqrt(len(log_returns))
    )

    assert abs(
        np.mean(log_returns) - theoretical
    ) < 4 * standard_error


def test_log_return_variance():

    _, paths = generate_paths(50000)

    log_returns = np.log(paths[-1] / S)

    theoretical_variance = sigma**2 * T

    empirical_variance = np.var(
        log_returns, ddof=1
    )

    assert empirical_variance == pytest.approx(
        theoretical_variance,
        rel=0.03
    )


# ==========================================
# OPTION PRICING VALIDATION
# ==========================================

@pytest.mark.parametrize(
    "option_type", ["call", "put"]
)
def test_black_scholes_benchmark(option_type):

    _, paths = generate_paths(100000)

    terminal = paths[-1]

    if option_type == "call":
        payoff = np.maximum(terminal - K, 0)
    else:
        payoff = np.maximum(K - terminal, 0)

    discounted = np.exp(-r * T) * payoff

    mc_price = np.mean(discounted)

    standard_error = (
        np.std(discounted, ddof=1)
        / np.sqrt(len(discounted))
    )

    analytical_price = black_scholes(
        S, K, T, r, sigma, option_type
    )

    assert abs(
        mc_price - analytical_price
    ) < 4 * standard_error


def test_monte_carlo_put_call_parity():

    _, paths = generate_paths(100000)

    terminal = paths[-1]

    call_payoff = np.maximum(terminal - K, 0)

    put_payoff = np.maximum(K - terminal, 0)

    discounted_difference = (
        np.exp(-r * T)
        * (call_payoff - put_payoff)
    )

    theoretical = S - K * np.exp(-r * T)

    empirical = np.mean(discounted_difference)

    standard_error = (
        np.std(discounted_difference, ddof=1)
        / np.sqrt(len(terminal))
    )

    assert abs(
        empirical - theoretical
    ) < 4 * standard_error


def test_zero_volatility():

    time, paths = simulate_paths(
        S, T, r, 0,
        n_paths=100,
        n_steps=50,
        seed=42
    )

    expected = S * np.exp(r * time)

    assert np.allclose(
        paths,
        expected[:, None]
    )
    