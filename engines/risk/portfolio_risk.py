
# CN Quant Lab
# Module 09 - Portfolio Risk Management

import numpy as np
import pandas as pd

from scipy.stats import norm

from engines.pricing.black_scholes import black_scholes
from engines.trading.option_strategies import build_strategy


# PORTFOLIO VALUATION

def portfolio_value(
    legs,
    S,
    T,
    r,
    sigma
):

    spot = np.asarray(S, dtype=float)

    value = np.zeros_like(spot)

    for kind, K, quantity in legs:

        if kind == "stock":

            value += quantity * spot

        elif kind in ("call", "put"):

            if T <= 0:

                if kind == "call":
                    price = np.maximum(spot - K, 0)
                else:
                    price = np.maximum(K - spot, 0)

            else:

                d1 = (
                    np.log(spot / K)
                    + (r + 0.5 * sigma**2) * T
                ) / (sigma * np.sqrt(T))

                d2 = d1 - sigma * np.sqrt(T)

                if kind == "call":

                    price = (
                        spot * norm.cdf(d1)
                        - K * np.exp(-r * T)
                        * norm.cdf(d2)
                    )

                else:

                    price = (
                        K * np.exp(-r * T)
                        * norm.cdf(-d2)
                        - spot * norm.cdf(-d1)
                    )

            value += quantity * price

        else:

            raise ValueError("Invalid instrument.")

    if value.ndim == 0:
        return float(value)

    return value


# PORTFOLIO DELTA

def portfolio_delta(
    legs,
    S,
    T,
    r,
    sigma
):

    delta = 0.0

    for kind, K, quantity in legs:

        if kind == "stock":

            delta += quantity

        else:

            d1 = (
                np.log(S / K)
                + (r + 0.5 * sigma**2) * T
            ) / (sigma * np.sqrt(T))

            if kind == "call":

                delta += quantity * norm.cdf(d1)

            elif kind == "put":

                delta += quantity * (
                    norm.cdf(d1) - 1
                )

            else:

                raise ValueError("Invalid instrument.")

    return delta


# EMPIRICAL RISK MEASURES

def risk_statistics(
    pnl,
    confidence=0.99
):

    pnl = np.asarray(pnl, dtype=float)

    if pnl.size == 0:
        raise ValueError("Empty P&L distribution.")

    if not np.isfinite(pnl).all():
        raise ValueError("Invalid P&L observations.")

    if not 0 < confidence < 1:
        raise ValueError("Invalid confidence level.")

    losses = -pnl

    var = np.quantile(
        losses,
        confidence
    )

    # Expected Shortfall:
    # Average of the worst tail probability

    sorted_losses = np.sort(losses)[::-1]

    tail_size = (
        len(losses) * (1 - confidence)
    )

    full_count = int(np.floor(tail_size))

    fractional_count = tail_size - full_count

    tail_sum = sorted_losses[:full_count].sum()

    if fractional_count > 0:

        tail_sum += (
            fractional_count
            * sorted_losses[full_count]
        )

    expected_shortfall = tail_sum / tail_size

    return {
        "VaR": float(var),
        "Expected Shortfall": float(expected_shortfall),
        "Mean PnL": float(np.mean(pnl)),
        "PnL Volatility": float(np.std(pnl)),
        "Worst PnL": float(np.min(pnl)),
        "Best PnL": float(np.max(pnl)),
        "Probability of Loss": float(np.mean(pnl < 0)),
        "Observations": len(pnl)
    }


# PARAMETRIC DELTA-NORMAL VAR

def parametric_var(
    legs,
    S=100,
    T=1,
    r=0.05,
    sigma=0.20,
    horizon_days=1,
    confidence=0.99,
    trading_days=252
):

    if min(S, T, sigma, trading_days) <= 0:
        raise ValueError("Invalid market parameters.")

    if not 0 < confidence < 1:
        raise ValueError("Invalid confidence level.")

    if not 0 < horizon_days / trading_days <= T:
        raise ValueError("Risk horizon exceeds maturity.")

    delta = portfolio_delta(
        legs, S, T, r, sigma
    )

    horizon = horizon_days / trading_days

    pnl_std = (
        abs(delta)
        * S
        * sigma
        * np.sqrt(horizon)
    )

    z = norm.ppf(confidence)

    var = z * pnl_std

    expected_shortfall = (
        pnl_std
        * norm.pdf(z)
        / (1 - confidence)
    )

    return {
        "VaR": float(var),
        "Expected Shortfall": float(expected_shortfall),
        "Portfolio Delta": float(delta),
        "Dollar Delta": float(delta * S),
        "PnL Volatility": float(pnl_std)
    }


# MONTE CARLO FULL REVALUATION

def monte_carlo_var(
    legs,
    S=100,
    T=1,
    r=0.05,
    sigma=0.20,
    horizon_days=1,
    confidence=0.99,
    n_simulations=50000,
    mu=0.0,
    seed=42,
    trading_days=252
):

    if min(S, T, sigma, trading_days) <= 0:
        raise ValueError("Invalid market parameters.")

    if n_simulations < 1:
        raise ValueError("Invalid simulation count.")

    horizon = horizon_days / trading_days

    if not 0 < horizon <= T:
        raise ValueError("Risk horizon exceeds maturity.")

    rng = np.random.default_rng(seed)

    Z = rng.standard_normal(n_simulations)

    # Physical-measure scenario generation
    # GBM with configurable expected return

    future_spots = S * np.exp(
        (mu - 0.5 * sigma**2) * horizon
        + sigma * np.sqrt(horizon) * Z
    )

    initial_value = portfolio_value(
        legs, S, T, r, sigma
    )

    future_values = portfolio_value(
        legs,
        future_spots,
        max(T - horizon, 0),
        r,
        sigma
    )

    pnl = future_values - initial_value

    statistics = risk_statistics(
        pnl,
        confidence
    )

    return {
        "statistics": statistics,
        "pnl": pnl,
        "future_spots": future_spots,
        "initial_value": initial_value
    }


# HISTORICAL SIMULATION VAR

def historical_var(
    legs,
    historical_returns,
    S=100,
    T=1,
    r=0.05,
    sigma=0.20,
    horizon_days=1,
    confidence=0.99,
    trading_days=252
):

    if min(S, T, sigma, trading_days) <= 0:
        raise ValueError("Invalid market parameters.")

    if horizon_days < 1:
        raise ValueError("Invalid risk horizon.")

    if horizon_days != int(horizon_days):
        raise ValueError("Horizon must be a whole number.")

    horizon_days = int(horizon_days)

    returns = np.asarray(
        historical_returns,
        dtype=float
    )

    if not np.isfinite(returns).all():
        raise ValueError("Invalid historical returns.")

    if np.any(returns <= -1):
        raise ValueError("Returns must exceed -100%.")

    if len(returns) < horizon_days:
        raise ValueError("Insufficient historical data.")

    horizon = horizon_days / trading_days

    if horizon > T:
        raise ValueError("Risk horizon exceeds maturity.")

    # Aggregate daily simple returns
    # into overlapping horizon returns

    log_returns = np.log1p(returns)

    aggregated_returns = (
        pd.Series(log_returns)
        .rolling(horizon_days)
        .sum()
        .dropna()
        .to_numpy()
    )

    future_spots = (
        S * np.exp(aggregated_returns)
    )

    initial_value = portfolio_value(
        legs, S, T, r, sigma
    )

    future_values = portfolio_value(
        legs,
        future_spots,
        max(T - horizon, 0),
        r,
        sigma
    )

    pnl = future_values - initial_value

    statistics = risk_statistics(
        pnl,
        confidence
    )

    return {
        "statistics": statistics,
        "pnl": pnl,
        "future_spots": future_spots,
        "initial_value": initial_value
    }


# SYNTHETIC HISTORICAL DATA
# For development and testing only

def generate_synthetic_returns(
    n_days=2500,
    sigma=0.20,
    mu=0.0,
    seed=123,
    trading_days=252
):

    rng = np.random.default_rng(seed)

    dt = 1 / trading_days

    log_returns = (
        (mu - 0.5 * sigma**2) * dt
        + sigma * np.sqrt(dt)
        * rng.standard_normal(n_days)
    )

    return np.expm1(log_returns)


# MODEL VALIDATION

if __name__ == "__main__":

    print("\n===== CN QUANT LAB =====")
    print("PORTFOLIO RISK MANAGEMENT")

    S = 100
    T = 1
    r = 0.05
    sigma = 0.20

    legs = build_strategy(
        "Bull Call Spread",
        S
    )

    legs = [
        (kind, K, qty * 100)
        for kind, K, qty in legs
    ]

    synthetic_returns = (
        generate_synthetic_returns()
    )

    results = []

    for confidence in [0.95, 0.99, 0.999]:

        parametric = parametric_var(
            legs,
            confidence=confidence,
            horizon_days=10
        )

        monte_carlo = monte_carlo_var(
            legs,
            confidence=confidence,
            horizon_days=10
        )

        historical = historical_var(
            legs,
            synthetic_returns,
            confidence=confidence,
            horizon_days=10
        )

        for method, result in [
            ("Parametric", parametric),
            ("Monte Carlo", monte_carlo["statistics"]),
            ("Synthetic Historical",
             historical["statistics"])
        ]:

            results.append({
                "Method": method,
                "Confidence": confidence,
                "VaR": result["VaR"],
                "Expected Shortfall":
                    result["Expected Shortfall"]
            })

            assert (
                result["Expected Shortfall"]
                >= result["VaR"] - 1e-8
            )

    df = pd.DataFrame(results)

    print("\nRisk comparison:")
    print(df.round(4).to_string(index=False))

    # VECTORISED PRICING VALIDATION

    for kind in ["call", "put"]:

        calculated = portfolio_value(
            [(kind, 100, 1)],
            S, T, r, sigma
        )

        benchmark = black_scholes(
            S, 100, T, r, sigma, kind
        )

        assert np.isclose(
            calculated,
            benchmark,
            atol=1e-10
        )

    # LINEAR PORTFOLIO VALIDATION

    stock = [("stock", 100, 100)]

    linear_risk = parametric_var(
        stock,
        confidence=0.99,
        horizon_days=1
    )

    theoretical_var = (
        100 * 100 * 0.20
        / np.sqrt(252)
        * norm.ppf(0.99)
    )

    assert np.isclose(
        linear_risk["VaR"],
        theoretical_var
    )

    # MONTE CARLO REPRODUCIBILITY

    mc1 = monte_carlo_var(stock, seed=42)
    mc2 = monte_carlo_var(stock, seed=42)

    assert np.array_equal(
        mc1["pnl"],
        mc2["pnl"]
    )

    print("\nRisk engine validation tests: PASSED")
