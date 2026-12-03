
import numpy as np
import pytest

from engines.trading.option_strategies import (
    build_strategy,
    analyze_strategy
)

from engines.pricing.black_scholes import black_scholes
from engines.pricing.greeks import calculate_greeks


STRATEGIES = [
    "Long Call",
    "Long Put",
    "Bull Call Spread",
    "Bear Put Spread",
    "Long Straddle",
    "Long Strangle",
    "Long Butterfly",
    "Iron Condor",
    "Covered Call",
    "Protective Put",
    "Collar",
    "Bullish Risk Reversal",
    "Bearish Risk Reversal",
    "Short Straddle",
    "Short Strangle"
]


@pytest.mark.parametrize("name", STRATEGIES)
def test_full_strategy_analysis(name):

    legs = build_strategy(name, 100, 0.10)
    result = analyze_strategy(legs)

    spots = result["payoff"]["Spot"].to_numpy()
    expected_payoff = np.zeros_like(spots)

    expected_cost = 0.0

    expected_greeks = {
        key: 0.0 for key in
        ["Delta", "Gamma", "Vega", "Theta", "Rho"]
    }

    for kind, strike, quantity in legs:

        if kind == "stock":

            expected_payoff += quantity * spots
            expected_cost += quantity * 100
            expected_greeks["Delta"] += quantity

        else:

            premium = black_scholes(
                100, strike, 1, 0.05, 0.20, kind
            )

            expected_cost += quantity * premium

            greeks = calculate_greeks(
                100, strike, 1, 0.05, 0.20, kind
            )

            for greek in expected_greeks:
                expected_greeks[greek] += (
                    quantity * greeks[greek]
                )

            if kind == "call":
                expected_payoff += quantity * np.maximum(
                    spots - strike, 0
                )
            else:
                expected_payoff += quantity * np.maximum(
                    strike - spots, 0
                )

    assert result["initial_cost"] == pytest.approx(
        expected_cost
    )

    assert np.allclose(
        result["payoff"]["Payoff"],
        expected_payoff
    )

    assert np.allclose(
        result["payoff"]["PnL"],
        expected_payoff - expected_cost
    )

    for greek in expected_greeks:

        assert result["greeks"][greek] == pytest.approx(
            expected_greeks[greek], abs=1e-10
        )

    assert len(result["legs"]) == len(legs)

    assert result["legs"]["Signed Cost"].sum() == (
        pytest.approx(expected_cost)
    )


@pytest.mark.parametrize(
    "kind, quantity",
    [
        ("call", 1),
        ("call", -1),
        ("put", 1),
        ("put", -1),
        ("stock", 1),
        ("stock", -1)
    ]
)
def test_single_position_risk(kind, quantity):

    result = analyze_strategy(
        [(kind, 100, quantity)]
    )

    cost = result["initial_cost"]

    if kind == "call":

        if quantity > 0:
            assert np.isposinf(result["max_profit"])
            assert result["max_loss"] == pytest.approx(cost)

        else:
            assert np.isposinf(result["max_loss"])
            assert result["max_profit"] == pytest.approx(-cost)

    elif kind == "put":

        if quantity > 0:
            assert result["max_profit"] == pytest.approx(100-cost)
            assert result["max_loss"] == pytest.approx(cost)

        else:
            assert result["max_profit"] == pytest.approx(-cost)
            assert result["max_loss"] == pytest.approx(100+cost)

    else:

        if quantity > 0:
            assert np.isposinf(result["max_profit"])
            assert result["max_loss"] == 100

        else:
            assert np.isposinf(result["max_loss"])
            assert result["max_profit"] == 100


@pytest.mark.parametrize(
    "name",
    [
        "Bull Call Spread",
        "Bear Put Spread",
        "Long Butterfly"
    ]
)
def test_bounded_strategy_risk(name):

    result = analyze_strategy(
        build_strategy(name, 100, 0.10)
    )

    width = 10 if name == "Long Butterfly" else 20

    cost = result["initial_cost"]

    assert result["max_profit"] == pytest.approx(
        width - cost
    )

    assert result["max_loss"] == pytest.approx(cost)


def test_iron_condor_risk():

    result = analyze_strategy(
        build_strategy("Iron Condor", 100, 0.10)
    )

    credit = -result["initial_cost"]

    assert result["max_profit"] == pytest.approx(credit)

    assert result["max_loss"] == pytest.approx(
        10 - credit
    )


@pytest.mark.parametrize("name", STRATEGIES)
def test_breakeven_reconciliation(name):

    legs = build_strategy(name, 100, 0.10)
    result = analyze_strategy(legs)

    for spot in result["break_evens"]:

        pnl = -result["initial_cost"]

        for kind, strike, quantity in legs:

            if kind == "stock":
                pnl += quantity * spot

            elif kind == "call":
                pnl += quantity * max(spot-strike, 0)

            else:
                pnl += quantity * max(strike-spot, 0)

        assert pnl == pytest.approx(0, abs=1e-6)


def test_exact_straddle_breakevens():

    result = analyze_strategy(
        build_strategy("Long Straddle", 100)
    )

    cost = result["initial_cost"]

    assert result["break_evens"] == pytest.approx(
        [100-cost, 100+cost]
    )


def test_exact_call_breakeven():

    result = analyze_strategy(
        [("call", 100, 1)]
    )

    assert result["break_evens"] == pytest.approx(
        [100 + result["initial_cost"]]
    )


def test_exact_put_breakeven():

    result = analyze_strategy(
        [("put", 100, 1)]
    )

    assert result["break_evens"] == pytest.approx(
        [100 - result["initial_cost"]]
    )


def test_grid_independence():

    legs = build_strategy("Long Butterfly", 100)

    coarse = analyze_strategy(legs, n_points=11)
    fine = analyze_strategy(legs, n_points=10001)

    for key in ["max_profit", "max_loss", "break_evens"]:
        assert coarse[key] == fine[key]


def test_offsetting_positions():

    result = analyze_strategy([
        ("call", 100, 10),
        ("call", 100, -10)
    ])

    assert result["initial_cost"] == pytest.approx(0)
    assert result["max_profit"] == pytest.approx(0)
    assert result["max_loss"] == pytest.approx(0)

    assert np.allclose(result["payoff"]["PnL"], 0)

    for value in result["greeks"].values():
        assert value == pytest.approx(0)


@pytest.mark.parametrize(
    "parameters",
    [
        {"S": 0},
        {"S": -100},
        {"T": 0},
        {"T": -1},
        {"sigma": 0},
        {"sigma": -0.20}
    ]
)
def test_invalid_market_parameters(parameters):

    with pytest.raises(ValueError):

        analyze_strategy(
            [("call", 100, 1)],
            **parameters
        )


@pytest.mark.parametrize("kind", ["call", "put"])
@pytest.mark.parametrize("strike", [0, -100])
def test_invalid_strike(kind, strike):

    with pytest.raises(ValueError):

        analyze_strategy([
            (kind, strike, 1)
        ])


def test_invalid_instrument():

    with pytest.raises(ValueError):

        analyze_strategy([
            ("invalid", 100, 1)
        ])
def test_tail_root_below_last_strike():

    from engines.trading.option_strategies import (
        analyze_strategy
    )

    legs = [
        ("stock", 100, 1),
        ("put", 120, 1)
    ]

    result = analyze_strategy(
        legs,
        S=100,
        T=1,
        r=0.05,
        sigma=0.20
    )

    assert result["initial_cost"] > 100

    assert (
        result["payoff"]["PnL"].iloc[0]
        > 0
    )