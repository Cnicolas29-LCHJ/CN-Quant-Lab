
import numpy as np
import pytest

from engines.trading.option_strategies import build_strategy


# ==========================================
# STRATEGY UNIVERSE
# ==========================================

STRATEGIES = [
    "Long Straddle",
    "Long Strangle",
    "Long Butterfly",
    "Iron Condor",
    "Bull Call Spread",
    "Bear Put Spread",
    "Collar",
    "Bullish Risk Reversal"
]


# ==========================================
# STRATEGY CONSTRUCTION
# ==========================================

@pytest.mark.parametrize("strategy", STRATEGIES)
def test_strategy_creation(strategy):

    legs = build_strategy(strategy, 100, 0.10)

    assert len(legs) > 0


@pytest.mark.parametrize("strategy", STRATEGIES)
def test_valid_instruments(strategy):

    legs = build_strategy(strategy, 100, 0.10)

    for kind, strike, quantity in legs:

        assert kind.lower() in ["call", "put", "stock"]


@pytest.mark.parametrize("strategy", STRATEGIES)
def test_valid_quantities(strategy):

    legs = build_strategy(strategy, 100, 0.10)

    for kind, strike, quantity in legs:

        assert np.isfinite(quantity)
        assert quantity != 0


@pytest.mark.parametrize("strategy", STRATEGIES)
def test_positive_option_strikes(strategy):

    legs = build_strategy(strategy, 100, 0.10)

    for kind, strike, quantity in legs:

        if kind.lower() != "stock":
            assert strike > 0


# ==========================================
# INDEPENDENT PAYOFF CALCULATION
# ==========================================

def calculate_payoff(legs, spot):

    spot = np.asarray(spot, dtype=float)

    total = np.zeros_like(spot)

    for kind, strike, quantity in legs:

        kind = kind.lower()

        if kind == "call":
            total += quantity * np.maximum(
                spot - strike, 0
            )

        elif kind == "put":
            total += quantity * np.maximum(
                strike - spot, 0
            )

        elif kind == "stock":
            total += quantity * spot

    return total


# ==========================================
# STRADDLE
# ==========================================

def test_straddle_at_the_money():

    legs = build_strategy("Long Straddle", 100, 0.10)

    assert calculate_payoff(legs, 100) == pytest.approx(0)


def test_straddle_symmetry():

    legs = build_strategy("Long Straddle", 100, 0.10)

    left = calculate_payoff(legs, 80)
    right = calculate_payoff(legs, 120)

    assert left == pytest.approx(right)


def test_straddle_large_market_move():

    legs = build_strategy("Long Straddle", 100, 0.10)

    center = calculate_payoff(legs, 100)

    assert calculate_payoff(legs, 70) > center
    assert calculate_payoff(legs, 130) > center


# ==========================================
# STRANGLE
# ==========================================

def test_strangle_at_the_money():

    legs = build_strategy("Long Strangle", 100, 0.10)

    assert calculate_payoff(legs, 100) == pytest.approx(0)


def test_strangle_tail_exposure():

    legs = build_strategy("Long Strangle", 100, 0.10)

    assert calculate_payoff(legs, 50) > 0
    assert calculate_payoff(legs, 150) > 0


# ==========================================
# BULL CALL SPREAD
# ==========================================

def test_bull_call_spread_monotonicity():

    legs = build_strategy("Bull Call Spread", 100, 0.10)

    spots = np.linspace(0, 200, 1000)

    payoff = calculate_payoff(legs, spots)

    assert np.all(np.diff(payoff) >= -1e-8)


def test_bull_call_spread_limited_upside():

    legs = build_strategy("Bull Call Spread", 100, 0.10)

    assert calculate_payoff(
        legs, 200
    ) == pytest.approx(
        calculate_payoff(legs, 300)
    )


# ==========================================
# BEAR PUT SPREAD
# ==========================================

def test_bear_put_spread_monotonicity():

    legs = build_strategy("Bear Put Spread", 100, 0.10)

    spots = np.linspace(0, 200, 1000)

    payoff = calculate_payoff(legs, spots)

    assert np.all(np.diff(payoff) <= 1e-8)


def test_bear_put_spread_limited_downside():

    legs = build_strategy("Bear Put Spread", 100, 0.10)

    assert calculate_payoff(
        legs, 10
    ) == pytest.approx(
        calculate_payoff(legs, 20)
    )


# ==========================================
# BUTTERFLY
# ==========================================

def test_butterfly_maximum_at_center():

    legs = build_strategy("Long Butterfly", 100, 0.10)

    center = calculate_payoff(legs, 100)

    assert center > calculate_payoff(legs, 50)
    assert center > calculate_payoff(legs, 150)


def test_butterfly_bounded_payoff():

    legs = build_strategy("Long Butterfly", 100, 0.10)

    assert calculate_payoff(legs, 50) == pytest.approx(0)

    assert calculate_payoff(legs, 150) == pytest.approx(0)


# ==========================================
# IRON CONDOR
# ==========================================

def test_iron_condor_center_exposure():

    legs = build_strategy("Iron Condor", 100, 0.10)

    center = calculate_payoff(legs, 100)

    assert center >= calculate_payoff(legs, 50)
    assert center >= calculate_payoff(legs, 150)


def test_iron_condor_bounded_tails():

    legs = build_strategy("Iron Condor", 100, 0.10)

    assert calculate_payoff(
        legs, 200
    ) == pytest.approx(
        calculate_payoff(legs, 300)
    )

    assert calculate_payoff(
        legs, 10
    ) == pytest.approx(
        calculate_payoff(legs, 20)
    )


# ==========================================
# COLLAR
# ==========================================

def test_collar_downside_protection():

    legs = build_strategy("Collar", 100, 0.10)

    assert calculate_payoff(
        legs, 10
    ) == pytest.approx(
        calculate_payoff(legs, 20)
    )


def test_collar_capped_upside():

    legs = build_strategy("Collar", 100, 0.10)

    assert calculate_payoff(
        legs, 200
    ) == pytest.approx(
        calculate_payoff(legs, 300)
    )


# ==========================================
# RISK REVERSAL
# ==========================================

def test_risk_reversal_directional_exposure():

    legs = build_strategy("Bullish Risk Reversal", 100, 0.10)

    spots = np.linspace(0, 200, 1000)

    payoff = calculate_payoff(legs, spots)

    assert np.all(np.diff(payoff) >= -1e-8)

# ==========================================
# ADDITIONAL STRATEGIES
# ==========================================

ADDITIONAL_STRATEGIES = [
    "Long Call",
    "Long Put",
    "Covered Call",
    "Protective Put",
    "Bearish Risk Reversal",
    "Short Straddle",
    "Short Strangle"
]


@pytest.mark.parametrize("strategy", ADDITIONAL_STRATEGIES)
def test_additional_strategy_creation(strategy):

    legs = build_strategy(strategy, 100, 0.10)

    assert len(legs) > 0

    for kind, strike, quantity in legs:

        assert kind in ["call", "put", "stock"]
        assert np.isfinite(quantity)
        assert quantity != 0

        if kind != "stock":
            assert strike > 0


# ==========================================
# LONG CALL
# ==========================================

@pytest.mark.parametrize(
    "spot, expected",
    [(80, 0), (100, 0), (120, 20)]
)
def test_long_call_payoff(spot, expected):

    legs = build_strategy("Long Call", 100, 0.10)

    assert calculate_payoff(
        legs, spot
    ) == pytest.approx(expected)


# ==========================================
# LONG PUT
# ==========================================

@pytest.mark.parametrize(
    "spot, expected",
    [(80, 20), (100, 0), (120, 0)]
)
def test_long_put_payoff(spot, expected):

    legs = build_strategy("Long Put", 100, 0.10)

    assert calculate_payoff(
        legs, spot
    ) == pytest.approx(expected)


# ==========================================
# COVERED CALL
# ==========================================

@pytest.mark.parametrize(
    "spot, expected",
    [(50, 50), (100, 100), (150, 110)]
)
def test_covered_call_payoff(spot, expected):

    legs = build_strategy("Covered Call", 100, 0.10)

    assert calculate_payoff(
        legs, spot
    ) == pytest.approx(expected)


# ==========================================
# PROTECTIVE PUT
# ==========================================

@pytest.mark.parametrize(
    "spot, expected",
    [(50, 90), (100, 100), (150, 150)]
)
def test_protective_put_payoff(spot, expected):

    legs = build_strategy("Protective Put", 100, 0.10)

    assert calculate_payoff(
        legs, spot
    ) == pytest.approx(expected)


# ==========================================
# BEARISH RISK REVERSAL
# ==========================================

@pytest.mark.parametrize(
    "spot, expected",
    [(70, 20), (100, 0), (130, -20)]
)
def test_bearish_risk_reversal(spot, expected):

    legs = build_strategy(
        "Bearish Risk Reversal", 100, 0.10
    )

    assert calculate_payoff(
        legs, spot
    ) == pytest.approx(expected)


def test_risk_reversal_symmetry():

    bullish = build_strategy(
        "Bullish Risk Reversal", 100, 0.10
    )

    bearish = build_strategy(
        "Bearish Risk Reversal", 100, 0.10
    )

    spots = np.linspace(0, 200, 1000)

    assert np.allclose(
        calculate_payoff(bullish, spots),
        -calculate_payoff(bearish, spots)
    )


# ==========================================
# SHORT STRADDLE
# ==========================================

@pytest.mark.parametrize(
    "spot, expected",
    [(70, -30), (100, 0), (130, -30)]
)
def test_short_straddle_payoff(spot, expected):

    legs = build_strategy(
        "Short Straddle", 100, 0.10
    )

    assert calculate_payoff(
        legs, spot
    ) == pytest.approx(expected)


def test_straddle_long_short_symmetry():

    long = build_strategy(
        "Long Straddle", 100, 0.10
    )

    short = build_strategy(
        "Short Straddle", 100, 0.10
    )

    spots = np.linspace(0, 200, 1000)

    assert np.allclose(
        calculate_payoff(long, spots),
        -calculate_payoff(short, spots)
    )


# ==========================================
# SHORT STRANGLE
# ==========================================

@pytest.mark.parametrize(
    "spot, expected",
    [(70, -20), (100, 0), (130, -20)]
)
def test_short_strangle_payoff(spot, expected):

    legs = build_strategy(
        "Short Strangle", 100, 0.10
    )

    assert calculate_payoff(
        legs, spot
    ) == pytest.approx(expected)


def test_strangle_long_short_symmetry():

    long = build_strategy(
        "Long Strangle", 100, 0.10
    )

    short = build_strategy(
        "Short Strangle", 100, 0.10
    )

    spots = np.linspace(0, 200, 1000)

    assert np.allclose(
        calculate_payoff(long, spots),
        -calculate_payoff(short, spots)
    )


# ==========================================
# INPUT VALIDATION
# ==========================================

def test_unknown_strategy():

    with pytest.raises(ValueError):

        build_strategy("Invalid Strategy", 100, 0.10)


@pytest.mark.parametrize("spot", [0, -100])
def test_invalid_strategy_spot(spot):

    with pytest.raises(ValueError):

        build_strategy("Long Call", spot, 0.10)


@pytest.mark.parametrize(
    "width", [-0.10, 0, 0.50, 0.60]
)
def test_invalid_strategy_width(width):

    with pytest.raises(ValueError):

        build_strategy("Long Call", 100, width)
