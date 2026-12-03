import numpy as np
import pytest

from engines.pricing.black_scholes import black_scholes
from engines.pricing.implied_volatility import implied_volatility


# ==========================================
# BLACK-SCHOLES REFERENCE TESTS
# ==========================================

def test_call_reference_price():
    price = black_scholes(100, 100, 1, 0.05, 0.20, "call")
    assert price == pytest.approx(10.45058357, abs=1e-6)


def test_put_reference_price():
    price = black_scholes(100, 100, 1, 0.05, 0.20, "put")
    assert price == pytest.approx(5.57352602, abs=1e-6)


# ==========================================
# PUT-CALL PARITY
# ==========================================

@pytest.mark.parametrize("S", [80, 100, 120])
@pytest.mark.parametrize("sigma", [0.10, 0.20, 0.50])
def test_put_call_parity(S, sigma):

    K, T, r = 100, 1, 0.05

    call = black_scholes(S, K, T, r, sigma, "call")
    put = black_scholes(S, K, T, r, sigma, "put")

    theoretical = S - K * np.exp(-r * T)

    assert call - put == pytest.approx(
        theoretical, abs=1e-8
    )


# ==========================================
# NO-ARBITRAGE BOUNDS
# ==========================================

@pytest.mark.parametrize("S", [70, 100, 130])
def test_call_bounds(S):

    K, T, r, sigma = 100, 1, 0.05, 0.20

    price = black_scholes(S, K, T, r, sigma, "call")

    lower = max(S - K * np.exp(-r * T), 0)

    assert lower - 1e-10 <= price <= S + 1e-10


@pytest.mark.parametrize("S", [70, 100, 130])
def test_put_bounds(S):

    K, T, r, sigma = 100, 1, 0.05, 0.20

    price = black_scholes(S, K, T, r, sigma, "put")

    lower = max(K * np.exp(-r * T) - S, 0)

    assert lower - 1e-10 <= price <= K * np.exp(-r * T) + 1e-10


# ==========================================
# FINANCIAL MONOTONICITY
# ==========================================

def test_call_increases_with_spot():

    low = black_scholes(90, 100, 1, 0.05, 0.20, "call")
    high = black_scholes(110, 100, 1, 0.05, 0.20, "call")

    assert high > low


def test_put_decreases_with_spot():

    low = black_scholes(90, 100, 1, 0.05, 0.20, "put")
    high = black_scholes(110, 100, 1, 0.05, 0.20, "put")

    assert high < low


@pytest.mark.parametrize("option_type", ["call", "put"])
def test_option_increases_with_volatility(option_type):

    low = black_scholes(100, 100, 1, 0.05, 0.10, option_type)
    high = black_scholes(100, 100, 1, 0.05, 0.40, option_type)

    assert high > low


# ==========================================
# IMPLIED VOLATILITY RECOVERY
# ==========================================

@pytest.mark.parametrize("option_type", ["call", "put"])
@pytest.mark.parametrize("sigma", [0.10, 0.20, 0.30, 0.50])
def test_implied_volatility_recovery(option_type, sigma):

    S, K, T, r = 100, 100, 1, 0.05

    market_price = black_scholes(
        S, K, T, r, sigma, option_type
    )

    recovered = implied_volatility(
        market_price, S, K, T, r, option_type
    )

    assert recovered == pytest.approx(sigma, abs=1e-8)


# ==========================================
# INVALID MARKET PRICES
# ==========================================

def test_invalid_call_price():

    with pytest.raises(ValueError):

        implied_volatility(
            150, 100, 100, 1, 0.05, "call"
        )


def test_invalid_put_price():

    with pytest.raises(ValueError):

        implied_volatility(
            -5, 100, 100, 1, 0.05, "put"
        )