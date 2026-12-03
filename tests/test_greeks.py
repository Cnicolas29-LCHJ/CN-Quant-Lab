import pytest

from engines.pricing.black_scholes import black_scholes
from engines.pricing.greeks import calculate_greeks


# ==========================================
# NUMERICAL DIFFERENTIATION
# ==========================================

@pytest.mark.parametrize("option_type", ["call", "put"])
@pytest.mark.parametrize("S", [80, 100, 120])
def test_delta(option_type, S):

    K, T, r, sigma = 100, 1, 0.05, 0.20
    h = 0.001

    greeks = calculate_greeks(
        S, K, T, r, sigma, option_type
    )

    up = black_scholes(
        S + h, K, T, r, sigma, option_type
    )

    down = black_scholes(
        S - h, K, T, r, sigma, option_type
    )

    numerical = (up - down) / (2 * h)

    assert greeks["Delta"] == pytest.approx(
        numerical, abs=1e-6
    )


@pytest.mark.parametrize("option_type", ["call", "put"])
@pytest.mark.parametrize("S", [80, 100, 120])
def test_gamma(option_type, S):

    K, T, r, sigma = 100, 1, 0.05, 0.20
    h = 0.01

    greeks = calculate_greeks(
        S, K, T, r, sigma, option_type
    )

    up = black_scholes(
        S + h, K, T, r, sigma, option_type
    )

    middle = black_scholes(
        S, K, T, r, sigma, option_type
    )

    down = black_scholes(
        S - h, K, T, r, sigma, option_type
    )

    numerical = (up - 2 * middle + down) / h**2

    assert greeks["Gamma"] == pytest.approx(
        numerical, abs=1e-6
    )


@pytest.mark.parametrize("option_type", ["call", "put"])
@pytest.mark.parametrize("S", [80, 100, 120])
def test_vega(option_type, S):

    K, T, r, sigma = 100, 1, 0.05, 0.20
    h = 0.0001

    greeks = calculate_greeks(
        S, K, T, r, sigma, option_type
    )

    up = black_scholes(
        S, K, T, r, sigma + h, option_type
    )

    down = black_scholes(
        S, K, T, r, sigma - h, option_type
    )

    numerical = (up - down) / (2 * h) / 100

    assert greeks["Vega"] == pytest.approx(
        numerical, abs=1e-6
    )


@pytest.mark.parametrize("option_type", ["call", "put"])
@pytest.mark.parametrize("S", [80, 100, 120])
def test_theta(option_type, S):

    K, T, r, sigma = 100, 1, 0.05, 0.20
    h = 0.0001

    greeks = calculate_greeks(
        S, K, T, r, sigma, option_type
    )

    longer = black_scholes(
        S, K, T + h, r, sigma, option_type
    )

    shorter = black_scholes(
        S, K, T - h, r, sigma, option_type
    )

    numerical = -(longer - shorter) / (2 * h) / 365

    assert greeks["Theta"] == pytest.approx(
        numerical, abs=1e-6
    )


@pytest.mark.parametrize("option_type", ["call", "put"])
@pytest.mark.parametrize("S", [80, 100, 120])
def test_rho(option_type, S):

    K, T, r, sigma = 100, 1, 0.05, 0.20
    h = 0.0001

    greeks = calculate_greeks(
        S, K, T, r, sigma, option_type
    )

    up = black_scholes(
        S, K, T, r + h, sigma, option_type
    )

    down = black_scholes(
        S, K, T, r - h, sigma, option_type
    )

    numerical = (up - down) / (2 * h) / 100

    assert greeks["Rho"] == pytest.approx(
        numerical, abs=1e-6
    )


# ==========================================
# FINANCIAL CONSISTENCY
# ==========================================

@pytest.mark.parametrize("S", [80, 100, 120])
def test_delta_parity(S):

    call = calculate_greeks(
        S, 100, 1, 0.05, 0.20, "call"
    )

    put = calculate_greeks(
        S, 100, 1, 0.05, 0.20, "put"
    )

    assert call["Delta"] - put["Delta"] == pytest.approx(
        1, abs=1e-8
    )


@pytest.mark.parametrize("S", [80, 100, 120])
def test_gamma_equality(S):

    call = calculate_greeks(
        S, 100, 1, 0.05, 0.20, "call"
    )

    put = calculate_greeks(
        S, 100, 1, 0.05, 0.20, "put"
    )

    assert call["Gamma"] == pytest.approx(
        put["Gamma"], abs=1e-8
    )


@pytest.mark.parametrize("S", [80, 100, 120])
def test_vega_equality(S):

    call = calculate_greeks(
        S, 100, 1, 0.05, 0.20, "call"
    )

    put = calculate_greeks(
        S, 100, 1, 0.05, 0.20, "put"
    )

    assert call["Vega"] == pytest.approx(
        put["Vega"], abs=1e-8
    )


@pytest.mark.parametrize("option_type", ["call", "put"])
def test_positive_gamma_and_vega(option_type):

    greeks = calculate_greeks(
        100, 100, 1, 0.05, 0.20, option_type
    )

    assert greeks["Gamma"] > 0
    assert greeks["Vega"] > 0
    