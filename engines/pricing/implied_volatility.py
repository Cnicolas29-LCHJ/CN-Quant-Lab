
# CN Quant Lab
# Module 05 - Implied Volatility Engine

import numpy as np
from scipy.optimize import brentq
from engines.pricing.black_scholes import black_scholes


def implied_volatility(
    market_price, S, K, T, r,
    option_type="call"
):

    # INPUT VALIDATION

    if min(S, K, T) <= 0:
        raise ValueError("Invalid market parameters.")

    if option_type not in ("call", "put"):
        raise ValueError("Invalid option type.")

    discounted_strike = K * np.exp(-r * T)

    # NO-ARBITRAGE BOUNDS

    if option_type == "call":
        lower_bound = max(S - discounted_strike, 0)
        upper_bound = S
    else:
        lower_bound = max(discounted_strike - S, 0)
        upper_bound = discounted_strike

    if not lower_bound < market_price < upper_bound:
        raise ValueError(
            "Market price violates strict pricing bounds "
            "for positive finite implied volatility."
        )

    # OBJECTIVE FUNCTION

    def objective(sigma):

        theoretical_price = black_scholes(
            S, K, T, r, sigma, option_type
        )

        return theoretical_price - market_price

    # BRENT ROOT-FINDING ALGORITHM

    sigma_min = 1e-8
    sigma_max = 5.0

    if objective(sigma_min) * objective(sigma_max) > 0:
        raise ValueError(
            "Implied volatility outside search range."
        )

    iv = brentq(
        objective,
        sigma_min,
        sigma_max,
        xtol=1e-12,
        maxiter=1000
    )

    return iv


# MODEL VALIDATION

if __name__ == "__main__":

    S = 100
    K = 100
    T = 1
    r = 0.05

    print("\n===== CN QUANT LAB =====")
    print("IMPLIED VOLATILITY ENGINE")

    for option_type in ["call", "put"]:

        for true_vol in [0.10, 0.20, 0.30, 0.50]:

            market_price = black_scholes(
                S, K, T, r,
                true_vol, option_type
            )

            recovered_vol = implied_volatility(
                market_price,
                S, K, T, r,
                option_type
            )

            error = abs(
                recovered_vol - true_vol
            )

            print(f"\nOption: {option_type.upper()}")
            print(f"Market price: {market_price:.4f}")
            print(f"Original vol: {true_vol:.2%}")
            print(f"Implied vol: {recovered_vol:.2%}")
            print(f"Recovery error: {error:.12f}")

            assert error < 1e-8

    print("\nAll volatility recovery tests: PASSED")
