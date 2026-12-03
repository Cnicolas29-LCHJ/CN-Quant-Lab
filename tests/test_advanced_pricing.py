
import numpy as np
import pytest

from scipy.stats import norm

from engines.pricing.black_scholes import black_scholes
from engines.pricing.greeks import calculate_greeks
from engines.pricing.implied_volatility import implied_volatility
from engines.pricing import volatility_surface as vs


# ==========================================
# BLACK-SCHOLES - INPUT VALIDATION
# ==========================================

@pytest.mark.parametrize("parameter", ["S", "K", "T", "sigma"])
@pytest.mark.parametrize("invalid", [0.0, -1.0])
def test_bs_invalid_parameters(parameter, invalid):

    params = {
        "S": 100,
        "K": 100,
        "T": 1,
        "r": 0.05,
        "sigma": 0.20
    }

    params[parameter] = invalid

    with pytest.raises(ValueError):
        black_scholes(**params)


@pytest.mark.parametrize("kind", ["future", "swap", "", None])
def test_bs_invalid_option_type(kind):

    with pytest.raises(ValueError):

        black_scholes(
            100, 100, 1, 0.05, 0.20, kind
        )


# ==========================================
# BLACK-SCHOLES - FINANCIAL PROPERTIES
# ==========================================

@pytest.mark.parametrize("kind", ["call", "put"])
@pytest.mark.parametrize("scale", [0.1, 2, 10, 100])
def test_bs_homogeneity(kind, scale):

    base = black_scholes(
        100, 110, 1, 0.05, 0.20, kind
    )

    scaled = black_scholes(
        100 * scale,
        110 * scale,
        1, 0.05, 0.20, kind
    )

    assert scaled == pytest.approx(
        scale * base
    )


@pytest.mark.parametrize("kind", ["call", "put"])
@pytest.mark.parametrize("S", [70, 100, 130])
def test_bs_near_expiration(kind, S):

    price = black_scholes(
        S, 100, 1e-10, 0.05, 0.20, kind
    )

    intrinsic = (
        max(S - 100, 0)
        if kind == "call"
        else max(100 - S, 0)
    )

    assert price == pytest.approx(
        intrinsic,
        abs=0.001
    )


@pytest.mark.parametrize("kind", ["call", "put"])
@pytest.mark.parametrize("S", [80, 100, 120])
def test_bs_low_volatility_limit(kind, S):

    discounted_strike = 100 * np.exp(-0.05)

    expected = (
        max(S - discounted_strike, 0)
        if kind == "call"
        else max(discounted_strike - S, 0)
    )

    actual = black_scholes(
        S, 100, 1, 0.05, 1e-6, kind
    )

    assert actual == pytest.approx(
        expected,
        abs=1e-7
    )


@pytest.mark.parametrize("kind", ["call", "put"])
def test_bs_high_volatility_limit(kind):

    actual = black_scholes(
        100, 100, 1, 0.05, 20, kind
    )

    expected = (
        100
        if kind == "call"
        else 100 * np.exp(-0.05)
    )

    assert actual == pytest.approx(
        expected,
        abs=1e-7
    )


@pytest.mark.parametrize("r", [-0.05, -0.01, 0, 0.05, 0.10])
def test_bs_parity_across_interest_rates(r):

    call = black_scholes(
        100, 110, 2, r, 0.25, "call"
    )

    put = black_scholes(
        100, 110, 2, r, 0.25, "put"
    )

    assert call - put == pytest.approx(
        100 - 110 * np.exp(-2 * r),
        abs=1e-10
    )


def test_bs_zero_rate_atm_analytical_price():

    S = 100
    sigma = 0.20
    T = 1

    expected = S * (
        2 * norm.cdf(sigma * np.sqrt(T) / 2)
        - 1
    )

    call = black_scholes(
        S, S, T, 0, sigma, "call"
    )

    put = black_scholes(
        S, S, T, 0, sigma, "put"
    )

    assert call == pytest.approx(expected)
    assert put == pytest.approx(expected)


# ==========================================
# GREEKS - INPUT VALIDATION
# ==========================================

@pytest.mark.parametrize("parameter", ["S", "K", "T", "sigma"])
@pytest.mark.parametrize("invalid", [0.0, -1.0])
def test_greeks_invalid_parameters(parameter, invalid):

    params = {
        "S": 100,
        "K": 100,
        "T": 1,
        "r": 0.05,
        "sigma": 0.20
    }

    params[parameter] = invalid

    with pytest.raises(ValueError):
        calculate_greeks(**params)


@pytest.mark.parametrize("kind", ["future", "swap", "", None])
def test_greeks_invalid_option_type(kind):

    with pytest.raises(ValueError):

        calculate_greeks(
            100, 100, 1, 0.05, 0.20, kind
        )


# ==========================================
# GREEKS - REFERENCE VALUES
# ==========================================

@pytest.mark.parametrize(
    "kind, expected_delta, expected_theta, expected_rho",
    [
        ("call", 0.63683065, -0.01757268, 0.53232482),
        ("put", -0.36316935, -0.00454214, -0.41890461)
    ]
)
def test_greeks_reference_values(
    kind,
    expected_delta,
    expected_theta,
    expected_rho
):

    result = calculate_greeks(
        100, 100, 1, 0.05, 0.20, kind
    )

    assert result["Delta"] == pytest.approx(
        expected_delta, abs=1e-7
    )

    assert result["Gamma"] == pytest.approx(
        0.01876202, abs=1e-7
    )

    assert result["Vega"] == pytest.approx(
        0.37524035, abs=1e-7
    )

    assert result["Theta"] == pytest.approx(
        expected_theta, abs=1e-7
    )

    assert result["Rho"] == pytest.approx(
        expected_rho, abs=1e-7
    )


# ==========================================
# GREEKS - FINANCIAL PROPERTIES
# ==========================================

@pytest.mark.parametrize("S", [20, 70, 100, 130, 300])
def test_delta_bounds(S):

    call = calculate_greeks(
        S, 100, 1, 0.05, 0.20, "call"
    )

    put = calculate_greeks(
        S, 100, 1, 0.05, 0.20, "put"
    )

    assert 0 <= call["Delta"] <= 1
    assert -1 <= put["Delta"] <= 0


@pytest.mark.parametrize("S", [70, 100, 130])
@pytest.mark.parametrize("T", [0.1, 1, 3])
def test_rho_sign(S, T):

    call = calculate_greeks(
        S, 100, T, 0.05, 0.20, "call"
    )

    put = calculate_greeks(
        S, 100, T, 0.05, 0.20, "put"
    )

    assert call["Rho"] > 0
    assert put["Rho"] < 0


@pytest.mark.parametrize("kind", ["call", "put"])
@pytest.mark.parametrize("S", [80, 100, 120])
def test_theta_negative_at_zero_rate(kind, S):

    result = calculate_greeks(
        S, 100, 1, 0, 0.20, kind
    )

    assert result["Theta"] < 0


@pytest.mark.parametrize("r", [-0.02, 0, 0.05, 0.10])
def test_theta_put_call_parity(r):

    call = calculate_greeks(
        100, 110, 2, r, 0.20, "call"
    )

    put = calculate_greeks(
        100, 110, 2, r, 0.20, "put"
    )

    expected = (
        -r * 110 * np.exp(-r * 2) / 365
    )

    assert (
        call["Theta"] - put["Theta"]
    ) == pytest.approx(
        expected,
        abs=1e-12
    )


@pytest.mark.parametrize("r", [-0.02, 0, 0.05, 0.10])
def test_rho_put_call_parity(r):

    call = calculate_greeks(
        100, 110, 2, r, 0.20, "call"
    )

    put = calculate_greeks(
        100, 110, 2, r, 0.20, "put"
    )

    expected = (
        110 * 2 * np.exp(-r * 2) / 100
    )

    assert (
        call["Rho"] - put["Rho"]
    ) == pytest.approx(expected)


@pytest.mark.parametrize(
    "S, kind, expected",
    [
        (300, "call", 1),
        (20, "call", 0),
        (300, "put", 0),
        (20, "put", -1)
    ]
)
def test_deep_itm_otm_delta(S, kind, expected):

    result = calculate_greeks(
        S, 100, 0.1, 0.05, 0.20, kind
    )

    assert result["Delta"] == pytest.approx(
        expected, abs=1e-8
    )


@pytest.mark.parametrize("kind", ["call", "put"])
def test_vega_gamma_identity(kind):

    S = 120
    T = 1.5
    sigma = 0.30

    result = calculate_greeks(
        S, 100, T, 0.05, sigma, kind
    )

    expected = (
        S**2 * sigma * T
        * result["Gamma"] / 100
    )

    assert result["Vega"] == pytest.approx(
        expected
    )


@pytest.mark.parametrize("kind", ["call", "put"])
def test_greeks_homogeneity(kind):

    base = calculate_greeks(
        100, 110, 1, 0.05, 0.20, kind
    )

    scaled = calculate_greeks(
        200, 220, 1, 0.05, 0.20, kind
    )

    assert scaled["Delta"] == pytest.approx(
        base["Delta"]
    )

    assert scaled["Gamma"] == pytest.approx(
        base["Gamma"] / 2
    )

    for greek in ["Vega", "Theta", "Rho"]:

        assert scaled[greek] == pytest.approx(
            2 * base[greek]
        )


# ==========================================
# IMPLIED VOLATILITY - INPUT VALIDATION
# ==========================================

@pytest.mark.parametrize("parameter", ["S", "K", "T"])
@pytest.mark.parametrize("invalid", [0.0, -1.0])
def test_iv_invalid_market_parameters(parameter, invalid):

    params = {
        "market_price": 10,
        "S": 100,
        "K": 100,
        "T": 1,
        "r": 0.05
    }

    params[parameter] = invalid

    with pytest.raises(
        ValueError,
        match="Invalid market parameters"
    ):

        implied_volatility(**params)


@pytest.mark.parametrize("kind", ["future", "swap", "", None])
def test_iv_invalid_option_type(kind):

    with pytest.raises(
        ValueError,
        match="Invalid option type"
    ):

        implied_volatility(
            10, 100, 100, 1, 0.05, kind
        )


# ==========================================
# IMPLIED VOLATILITY - NO ARBITRAGE
# ==========================================

@pytest.mark.parametrize("kind", ["call", "put"])
@pytest.mark.parametrize("S", [80, 100, 120])
@pytest.mark.parametrize("boundary", ["lower", "upper"])
def test_iv_strict_pricing_bounds(kind, S, boundary):

    discounted_strike = 100 * np.exp(-0.05)

    if kind == "call":

        lower = max(S - discounted_strike, 0)
        upper = S

    else:

        lower = max(discounted_strike - S, 0)
        upper = discounted_strike

    price = lower if boundary == "lower" else upper

    with pytest.raises(
        ValueError,
        match="strict pricing bounds"
    ):

        implied_volatility(
            price, S, 100, 1, 0.05, kind
        )


@pytest.mark.parametrize("kind", ["call", "put"])
def test_iv_outside_search_range(kind):

    # 600% volatility exceeds the 500% solver limit.

    price = black_scholes(
        100, 100, 1, 0.05, 6.0, kind
    )

    with pytest.raises(
        ValueError,
        match="outside search range"
    ):

        implied_volatility(
            price, 100, 100, 1, 0.05, kind
        )


# ==========================================
# IMPLIED VOLATILITY - NUMERICAL INVERSION
# ==========================================

@pytest.mark.parametrize("kind", ["call", "put"])
@pytest.mark.parametrize("sigma", [0.01, 0.05, 0.2, 1, 3, 4.9])
def test_iv_extended_volatility_range(kind, sigma):

    price = black_scholes(
        100, 100, 1, 0, sigma, kind
    )

    recovered = implied_volatility(
        price, 100, 100, 1, 0, kind
    )

    assert recovered == pytest.approx(
        sigma, abs=1e-8
    )


@pytest.mark.parametrize("kind", ["call", "put"])
@pytest.mark.parametrize("r", [-0.05, 0, 0.10])
@pytest.mark.parametrize("T", [0.25, 1, 3])
def test_iv_rates_and_maturities(kind, r, T):

    sigma = 0.30

    price = black_scholes(
        100, 105, T, r, sigma, kind
    )

    recovered = implied_volatility(
        price, 100, 105, T, r, kind
    )

    assert recovered == pytest.approx(
        sigma, abs=1e-8
    )


@pytest.mark.parametrize("kind", ["call", "put"])
def test_iv_monotonicity_in_premium(kind):

    vols = [0.10, 0.20, 0.40, 0.80]

    premiums = [
        black_scholes(
            100, 100, 1, 0.05, sigma, kind
        )
        for sigma in vols
    ]

    recovered = [
        implied_volatility(
            price, 100, 100, 1, 0.05, kind
        )
        for price in premiums
    ]

    assert np.all(np.diff(recovered) > 0)


@pytest.mark.parametrize("S", [80, 100, 120])
def test_call_put_implied_volatility_consistency(S):

    sigma = 0.35

    call = black_scholes(
        S, 100, 1, 0.05, sigma, "call"
    )

    put = black_scholes(
        S, 100, 1, 0.05, sigma, "put"
    )

    call_iv = implied_volatility(
        call, S, 100, 1, 0.05, "call"
    )

    put_iv = implied_volatility(
        put, S, 100, 1, 0.05, "put"
    )

    assert call_iv == pytest.approx(
        put_iv, abs=1e-8
    )


# ==========================================
# VOLATILITY SURFACE - FIXTURE
# ==========================================

@pytest.fixture(scope="module")
def default_surface():

    return vs.generate_volatility_surface()


# ==========================================
# VOLATILITY SURFACE - FINANCIAL PROPERTIES
# ==========================================

def test_surface_forward_option_selection(default_surface):

    forward = 100 * np.exp(
        0.05 * default_surface["Maturity"]
    )

    expected = np.where(
        default_surface["Strike"] < forward,
        "put",
        "call"
    )

    np.testing.assert_array_equal(
        default_surface["Option Type"],
        expected
    )


def test_surface_synthetic_volatility_formula(default_surface):

    m = default_surface["Moneyness"]
    T = default_surface["Maturity"]

    expected = (
        0.20
        - 0.15 * np.log(m)
        + 0.40 * np.log(m)**2
        + 0.025 * np.sqrt(T)
    )

    expected = np.maximum(expected, 0.01)

    np.testing.assert_allclose(
        default_surface["Original Volatility"],
        expected,
        atol=1e-12
    )


def test_surface_strike_scaling():

    base = vs.generate_volatility_surface(S=100)

    scaled = vs.generate_volatility_surface(S=200)

    np.testing.assert_allclose(
        scaled["Strike"],
        2 * base["Strike"]
    )

    np.testing.assert_allclose(
        scaled["Synthetic Price"],
        2 * base["Synthetic Price"],
        atol=1e-10
    )

    np.testing.assert_allclose(
        scaled["Implied Volatility"],
        base["Implied Volatility"],
        atol=1e-8
    )


def test_surface_individual_option_pricing_bounds(default_surface):

    S = 100

    discounted_strikes = (
        default_surface["Strike"]
        * np.exp(
            -0.05 * default_surface["Maturity"]
        )
    )

    is_call = (
        default_surface["Option Type"] == "call"
    )

    lower = np.where(
        is_call,
        np.maximum(S - discounted_strikes, 0),
        np.maximum(discounted_strikes - S, 0)
    )

    upper = np.where(
        is_call,
        S,
        discounted_strikes
    )

    prices = default_surface["Synthetic Price"]

    assert np.all(prices > lower)
    assert np.all(prices < upper)


# ==========================================
# VOLATILITY SURFACE - ERROR HANDLING
# ==========================================

def test_surface_iv_failure_handling(monkeypatch):

    def failed_inversion(*args, **kwargs):

        raise ValueError(
            "Simulated numerical inversion failure"
        )

    monkeypatch.setattr(
        vs,
        "implied_volatility",
        failed_inversion
    )

    result = vs.generate_volatility_surface()

    assert len(result) == 279

    assert result[
        "Implied Volatility"
    ].isna().all()

    assert result[
        "Recovery Error"
    ].isna().all()

    assert np.isfinite(
        result["Synthetic Price"]
    ).all()


def test_surface_partial_iv_failure(monkeypatch):

    original_solver = vs.implied_volatility

    counter = {"calls": 0}

    def partial_failure(*args, **kwargs):

        counter["calls"] += 1

        if counter["calls"] == 1:

            raise ValueError(
                "Simulated inversion failure"
            )

        return original_solver(*args, **kwargs)

    monkeypatch.setattr(
        vs,
        "implied_volatility",
        partial_failure
    )

    result = vs.generate_volatility_surface()

    assert len(result) == 279

    assert result[
        "Implied Volatility"
    ].isna().sum() == 1

    assert result[
        "Implied Volatility"
    ].notna().sum() == 278


def test_surface_volatility_floor():

    result = vs.generate_volatility_surface(
        S=100,
        r=0,
        base_vol=-0.10,
        skew=0,
        curvature=0,
        term_structure=0
    )

    np.testing.assert_allclose(
        result["Original Volatility"],
        0.01
    )


@pytest.mark.parametrize("S", [0, -100])
def test_surface_invalid_spot(S):

    with pytest.raises(ValueError):

        vs.generate_volatility_surface(S=S)
