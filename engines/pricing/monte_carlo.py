
# CN Quant Lab
# Module 04 - Monte Carlo Pricing Engine

import numpy as np


def monte_carlo_price(
    S, K, T, r, sigma,
    option_type="call",
    n_simulations=100_000,
    seed=42
):

    if min(S, K, T, sigma) <= 0:
        raise ValueError("Invalid market parameters.")

    if n_simulations < 2:
        raise ValueError("At least two simulations required.")

    if option_type not in ("call", "put"):
        raise ValueError("Choose 'call' or 'put'.")

    rng = np.random.default_rng(seed)

    # Standard normal random variables
    Z = rng.standard_normal(n_simulations)

    # Terminal asset prices
    ST = S * np.exp(
        (r - 0.5 * sigma**2) * T
        + sigma * np.sqrt(T) * Z
    )

    # Option payoffs
    if option_type == "call":
        payoffs = np.maximum(ST - K, 0)
    else:
        payoffs = np.maximum(K - ST, 0)

    # Discounted payoffs
    discounted = np.exp(-r * T) * payoffs

    # Monte Carlo price
    price = np.mean(discounted)

    # Statistical uncertainty
    standard_error = (
        np.std(discounted, ddof=1)
        / np.sqrt(n_simulations)
    )

    # 95% confidence interval
    ci_lower = price - 1.96 * standard_error
    ci_upper = price + 1.96 * standard_error

    return {
        "price": price,
        "standard_error": standard_error,
        "ci_lower": ci_lower,
        "ci_upper": ci_upper,
        "terminal_prices": ST,
        "discounted_payoffs": discounted
    }


def simulate_paths(
    S, T, r, sigma,
    n_paths=100,
    n_steps=252,
    seed=42
):

    rng = np.random.default_rng(seed)

    dt = T / n_steps

    Z = rng.standard_normal(
        (n_steps, n_paths)
    )

    increments = (
        (r - 0.5 * sigma**2) * dt
        + sigma * np.sqrt(dt) * Z
    )

    log_paths = np.cumsum(
        increments, axis=0
    )

    paths = S * np.exp(log_paths)

    paths = np.vstack([
        np.full((1, n_paths), S),
        paths
    ])

    time = np.linspace(0, T, n_steps + 1)

    return time, paths


if __name__ == "__main__":

    from engines.pricing.black_scholes import black_scholes

    S = 100
    K = 100
    T = 1
    r = 0.05
    sigma = 0.20

    print("\n===== CN QUANT LAB =====")
    print("MONTE CARLO PRICING ENGINE")

    for option in ["call", "put"]:

        result = monte_carlo_price(
            S, K, T, r, sigma, option
        )

        bs_price = black_scholes(
            S, K, T, r, sigma, option
        )

        error = abs(result["price"] - bs_price)

        print(f"\n--- {option.upper()} ---")
        print(f"Simulations: 100,000")
        print(f"Black-Scholes: {bs_price:.4f}")
        print(f"Monte Carlo: {result['price']:.4f}")
        print(f"Absolute Error: {error:.4f}")
        print(
            f"Standard Error: "
            f"{result['standard_error']:.4f}"
        )
        print(
            f"95% Confidence Interval: "
            f"[{result['ci_lower']:.4f}, "
            f"{result['ci_upper']:.4f}]"
        )

        inside = (
            result["ci_lower"]
            <= bs_price
            <= result["ci_upper"]
        )

        print(f"Benchmark inside CI: {inside}")
