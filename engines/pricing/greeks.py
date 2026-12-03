
# CN Quant Lab
# Module 02 - Greeks and Risk Analytics

import numpy as np
from scipy.stats import norm


def calculate_greeks(S, K, T, r, sigma, option_type="call"):

    if min(S, K, T, sigma) <= 0:
        raise ValueError("S, K, T and sigma must be positive.")

    if option_type not in ("call", "put"):
        raise ValueError("Choose 'call' or 'put'.")

    d1 = (
        np.log(S / K) + (r + sigma**2 / 2) * T
    ) / (sigma * np.sqrt(T))

    d2 = d1 - sigma * np.sqrt(T)

    # Gamma
    gamma = norm.pdf(d1) / (S * sigma * np.sqrt(T))

    # Vega per 1 percentage point
    vega = S * norm.pdf(d1) * np.sqrt(T) / 100

    # Common Theta component
    theta_base = (
        -S * norm.pdf(d1) * sigma
        / (2 * np.sqrt(T))
    )

    if option_type == "call":

        delta = norm.cdf(d1)

        theta = (
            theta_base
            - r * K * np.exp(-r*T) * norm.cdf(d2)
        )

        rho = K * T * np.exp(-r*T) * norm.cdf(d2)

    else:

        delta = norm.cdf(d1) - 1

        theta = (
            theta_base
            + r * K * np.exp(-r*T) * norm.cdf(-d2)
        )

        rho = -K * T * np.exp(-r*T) * norm.cdf(-d2)

    return {
        "Delta": delta,
        "Gamma": gamma,
        "Vega": vega,
        "Theta": theta / 365,
        "Rho": rho / 100
    }


if __name__ == "__main__":

    S = 100
    K = 100
    T = 1
    r = 0.05
    sigma = 0.20

    for option in ["call", "put"]:

        results = calculate_greeks(
            S, K, T, r, sigma, option
        )

        print(f"\n===== {option.upper()} GREEKS =====")

        for name, value in results.items():
            print(f"{name}: {value:.6f}")
