
# CN Quant Lab
# Module 01 - Black-Scholes Pricing Engine

import numpy as np
from scipy.stats import norm


def black_scholes(S, K, T, r, sigma, option_type="call"):
    """
    Price a European option using the Black-Scholes model.

    S: Underlying asset price
    K: Strike price
    T: Time to maturity in years
    r: Risk-free interest rate
    sigma: Annualized volatility
    """

    if min(S, K, T, sigma) <= 0:
        raise ValueError("S, K, T and sigma must be positive.")

    d1 = (
        np.log(S / K) + (r + sigma**2 / 2) * T
    ) / (sigma * np.sqrt(T))

    d2 = d1 - sigma * np.sqrt(T)

    if option_type == "call":
        price = S * norm.cdf(d1) - K * np.exp(-r*T) * norm.cdf(d2)

    elif option_type == "put":
        price = K * np.exp(-r*T) * norm.cdf(-d2) - S * norm.cdf(-d1)

    else:
        raise ValueError("Choose 'call' or 'put'.")

    return price


if __name__ == "__main__":

    # Market parameters

    S = 100
    K = 100
    T = 1
    r = 0.05
    sigma = 0.20

    # Option pricing

    call = black_scholes(S, K, T, r, sigma, "call")
    put = black_scholes(S, K, T, r, sigma, "put")

    print("===== CN QUANT LAB =====")
    print(f"Call price: {call:.4f} EUR")
    print(f"Put price: {put:.4f} EUR")

    # Put-call parity validation

    parity_error = call - put - (S - K * np.exp(-r*T))

    print(f"Put-call parity error: {parity_error:.10f}")

    assert abs(parity_error) < 1e-10
    print("Put-call parity: PASSED")
