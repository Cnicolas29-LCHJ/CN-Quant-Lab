
# CN Quant Lab
# Module 08 - Options Strategy Builder

import numpy as np
import pandas as pd

from engines.pricing.black_scholes import black_scholes
from engines.pricing.greeks import calculate_greeks


# STRATEGY LIBRARY

def build_strategy(strategy, S, width=0.10):

    if S <= 0 or not 0 < width < 0.5:
        raise ValueError("Invalid spot or strike width.")

    lower = S * (1 - width)
    upper = S * (1 + width)

    lower_outer = S * (1 - 2 * width)
    upper_outer = S * (1 + 2 * width)

    strategies = {

        "Long Call": [
            ("call", S, 1)
        ],

        "Long Put": [
            ("put", S, 1)
        ],

        "Bull Call Spread": [
            ("call", lower, 1),
            ("call", upper, -1)
        ],

        "Bear Put Spread": [
            ("put", upper, 1),
            ("put", lower, -1)
        ],

        "Long Straddle": [
            ("call", S, 1),
            ("put", S, 1)
        ],

        "Long Strangle": [
            ("put", lower, 1),
            ("call", upper, 1)
        ],

        "Long Butterfly": [
            ("call", lower, 1),
            ("call", S, -2),
            ("call", upper, 1)
        ],

        "Iron Condor": [
            ("put", lower_outer, 1),
            ("put", lower, -1),
            ("call", upper, -1),
            ("call", upper_outer, 1)
        ],

        "Covered Call": [
            ("stock", S, 1),
            ("call", upper, -1)
        ],

        "Protective Put": [
            ("stock", S, 1),
            ("put", lower, 1)
        ],

        "Collar": [
            ("stock", S, 1),
            ("put", lower, 1),
            ("call", upper, -1)
        ],

        "Bullish Risk Reversal": [
            ("put", lower, -1),
            ("call", upper, 1)
        ],

        "Bearish Risk Reversal": [
            ("put", lower, 1),
            ("call", upper, -1)
        ],

        "Short Straddle": [
            ("call", S, -1),
            ("put", S, -1)
        ],

        "Short Strangle": [
            ("put", lower, -1),
            ("call", upper, -1)
        ]
    }

    if strategy not in strategies:
        raise ValueError("Unknown strategy.")

    return strategies[strategy]


# STRATEGY PRICING AND RISK ENGINE

def analyze_strategy(
    legs,
    S=100,
    T=1,
    r=0.05,
    sigma=0.20,
    n_points=501
):

    if min(S, T, sigma) <= 0:
        raise ValueError("Invalid market parameters.")

    spot_range = np.linspace(
        0, S * 2.5, n_points
    )

    total_payoff = np.zeros(n_points)

    initial_cost = 0.0

    total_greeks = {
        "Delta": 0.0,
        "Gamma": 0.0,
        "Vega": 0.0,
        "Theta": 0.0,
        "Rho": 0.0
    }

    records = []

    for option_type, K, quantity in legs:

        if option_type == "stock":

            premium = S

            payoff = quantity * spot_range

            leg_greeks = {
                "Delta": 1.0,
                "Gamma": 0.0,
                "Vega": 0.0,
                "Theta": 0.0,
                "Rho": 0.0
            }

        elif option_type in ("call", "put"):

            if K <= 0:
                raise ValueError("Invalid strike.")

            premium = black_scholes(
                S, K, T, r,
                sigma, option_type
            )

            leg_greeks = calculate_greeks(
                S, K, T, r,
                sigma, option_type
            )

            if option_type == "call":

                payoff = quantity * np.maximum(
                    spot_range - K, 0
                )

            else:

                payoff = quantity * np.maximum(
                    K - spot_range, 0
                )

        else:

            raise ValueError("Invalid instrument.")

        signed_premium = quantity * premium

        initial_cost += signed_premium

        total_payoff += payoff

        for greek in total_greeks:

            total_greeks[greek] += (
                quantity * leg_greeks[greek]
            )

        records.append({
            "Instrument": option_type.upper(),
            "Position": (
                "LONG" if quantity > 0 else "SHORT"
            ),
            "Strike": K if option_type != "stock"
                      else np.nan,
            "Quantity": quantity,
            "Unit Price": premium,
            "Signed Cost": signed_premium,
            "Delta": quantity * leg_greeks["Delta"],
            "Gamma": quantity * leg_greeks["Gamma"],
            "Vega": quantity * leg_greeks["Vega"],
            "Theta": quantity * leg_greeks["Theta"],
            "Rho": quantity * leg_greeks["Rho"]
        })

    # PNL AT EXPIRATION
    # Premium financing excluded

    pnl = total_payoff - initial_cost

    # EXACT PIECEWISE LINEAR RISK ANALYSIS

    strikes = sorted(set(
        [0.0] +
        [K for kind, K, q in legs
         if kind != "stock"]
    ))

    def terminal_pnl(spot):

        value = -initial_cost

        for kind, K, q in legs:

            if kind == "stock":
                value += q * spot

            elif kind == "call":
                value += q * max(spot - K, 0)

            else:
                value += q * max(K - spot, 0)

        return value

    values = [
        terminal_pnl(x) for x in strikes
    ]

    tail_slope = sum(
        q for kind, K, q in legs
        if kind in ("stock", "call")
    )

    max_profit = (
        np.inf if tail_slope > 0
        else max(values)
    )

    max_loss = (
        np.inf if tail_slope < 0
        else max(0.0, -min(values))
    )

    # BREAK-EVEN POINTS

    break_evens = []

    for i in range(len(strikes) - 1):

        x1, x2 = strikes[i:i+2]
        y1, y2 = values[i:i+2]

        if abs(y1) < 1e-10:
            break_evens.append(x1)

        if y1 * y2 < 0:

            root = x1 - (
                y1 * (x2 - x1) / (y2 - y1)
            )

            break_evens.append(root)

    if abs(values[-1]) < 1e-10:
        break_evens.append(strikes[-1])

    if tail_slope != 0:

        root = strikes[-1] - (
            values[-1] / tail_slope
        )

        if root > strikes[-1]:
            break_evens.append(root)

    break_evens = sorted(set(
        round(x, 8) for x in break_evens
    ))

    df_payoff = pd.DataFrame({
        "Spot": spot_range,
        "Payoff": total_payoff,
        "PnL": pnl
    })

    df_legs = pd.DataFrame(records)

    return {
        "legs": df_legs,
        "payoff": df_payoff,
        "initial_cost": initial_cost,
        "max_profit": max_profit,
        "max_loss": max_loss,
        "break_evens": break_evens,
        "greeks": total_greeks
    }


# MODEL VALIDATION

if __name__ == "__main__":

    print("\n===== CN QUANT LAB =====")
    print("OPTIONS STRATEGY BUILDER")

    test_strategies = [
        "Bull Call Spread",
        "Bear Put Spread",
        "Long Straddle",
        "Long Strangle",
        "Long Butterfly",
        "Iron Condor",
        "Collar",
        "Bullish Risk Reversal"
    ]

    for name in test_strategies:

        legs = build_strategy(name, 100)

        result = analyze_strategy(legs)

        print(f"\n{name}")

        print(
            f"Initial cost: "
            f"{result['initial_cost']:.4f}"
        )

        print(
            f"Maximum profit: "
            f"{result['max_profit']:.4f}"
        )

        print(
            f"Maximum loss: "
            f"{result['max_loss']:.4f}"
        )

        print(
            f"Break-even: "
            f"{result['break_evens']}"
        )

        assert np.isfinite(
            result["payoff"].to_numpy()
        ).all()

    # BULL CALL SPREAD TEST

    bull = analyze_strategy(
        build_strategy("Bull Call Spread", 100)
    )

    assert np.isclose(
        bull["max_profit"] + bull["initial_cost"],
        20.0
    )

    # LONG STRADDLE TEST

    straddle = analyze_strategy(
        build_strategy("Long Straddle", 100)
    )

    assert np.isinf(straddle["max_profit"])

    assert np.isclose(
        straddle["max_loss"],
        straddle["initial_cost"]
    )

    # BUTTERFLY TEST

    butterfly = analyze_strategy(
        build_strategy("Long Butterfly", 100)
    )

    assert np.isclose(
        butterfly["max_profit"]
        + butterfly["initial_cost"],
        10.0
    )

    print("\nStrategy validation tests: PASSED")
