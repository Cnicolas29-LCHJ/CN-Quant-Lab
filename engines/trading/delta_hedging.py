
# CN Quant Lab
# Module 07 - Dynamic Delta Hedging Engine

import numpy as np
import pandas as pd

from engines.pricing.black_scholes import black_scholes
from engines.pricing.greeks import calculate_greeks
from engines.pricing.monte_carlo import simulate_paths


def dynamic_delta_hedging(
    S=100,
    K=100,
    T=1,
    r=0.05,
    sigma=0.20,
    option_type="call",
    n_steps=252,
    hedge_frequency=1,
    transaction_cost=0.001,
    seed=42
):

    if min(S, K, T, sigma) <= 0:
        raise ValueError("Invalid market parameters.")

    if n_steps < 1 or hedge_frequency < 1:
        raise ValueError("Invalid hedging frequency.")

    if transaction_cost < 0:
        raise ValueError("Invalid transaction cost.")

    if option_type not in ("call", "put"):
        raise ValueError("Invalid option type.")

    # 1. SIMULATE UNDERLYING PRICE

    time, paths = simulate_paths(
        S, T, r, sigma,
        n_paths=1,
        n_steps=n_steps,
        seed=seed
    )

    prices = paths[:, 0]

    dt = T / n_steps

    # 2. INITIAL OPTION PREMIUM

    premium = black_scholes(
        S, K, T, r,
        sigma, option_type
    )

    initial_delta = calculate_greeks(
        S, K, T, r,
        sigma, option_type
    )["Delta"]

    # 3. INITIAL HEDGE

    shares = initial_delta

    initial_cost = (
        abs(shares) * S * transaction_cost
    )

    cash = premium - shares * S - initial_cost

    cumulative_costs = initial_cost

    total_turnover = abs(shares) * S

    records = [{
        "Time": 0.0,
        "Spot": S,
        "Option Price": premium,
        "Option Delta": initial_delta,
        "Shares Held": shares,
        "Net Delta": shares - initial_delta,
        "Cash Account": cash,
        "Hedged PnL": -initial_cost,
        "Unhedged PnL": 0.0,
        "Transaction Costs": cumulative_costs,
        "Turnover": total_turnover
    }]

    # 4. DYNAMIC REBALANCING

    for i in range(1, n_steps + 1):

        spot = prices[i]

        remaining_T = max(T - time[i], 0)

        # Cash earns or pays risk-free interest

        cash *= np.exp(r * dt)

        # 5. EXPIRATION AND SETTLEMENT

        if i == n_steps:

            if option_type == "call":
                option_value = max(spot - K, 0)
            else:
                option_value = max(K - spot, 0)

            # Close the stock hedge

            closing_cost = (
                abs(shares)
                * spot
                * transaction_cost
            )

            cash += shares * spot - closing_cost

            cumulative_costs += closing_cost

            total_turnover += abs(shares) * spot

            shares = 0.0

            # Settle the short option

            cash -= option_value

            hedged_pnl = cash

            unhedged_pnl = (
                premium * np.exp(r * T)
                - option_value
            )

            records.append({
                "Time": time[i],
                "Spot": spot,
                "Option Price": 0.0,
                "Option Delta": 0.0,
                "Shares Held": 0.0,
                "Net Delta": 0.0,
                "Cash Account": cash,
                "Hedged PnL": hedged_pnl,
                "Unhedged PnL": unhedged_pnl,
                "Transaction Costs": cumulative_costs,
                "Turnover": total_turnover
            })

            continue

        # 6. MARK-TO-MARKET OPTION VALUE

        option_value = black_scholes(
            spot, K, remaining_T,
            r, sigma, option_type
        )

        current_delta = calculate_greeks(
            spot, K, remaining_T,
            r, sigma, option_type
        )["Delta"]

        # 7. REBALANCE THE HEDGE

        if i % hedge_frequency == 0:

            shares_to_trade = (
                current_delta - shares
            )

            trade_value = shares_to_trade * spot

            trading_cost = (
                abs(trade_value)
                * transaction_cost
            )

            cash -= trade_value + trading_cost

            cumulative_costs += trading_cost

            total_turnover += abs(trade_value)

            shares = current_delta

        # 8. PORTFOLIO PROFIT AND LOSS

        hedged_pnl = (
            cash
            + shares * spot
            - option_value
        )

        unhedged_pnl = (
            premium * np.exp(r * time[i])
            - option_value
        )

        records.append({
            "Time": time[i],
            "Spot": spot,
            "Option Price": option_value,
            "Option Delta": current_delta,
            "Shares Held": shares,
            "Net Delta": shares - current_delta,
            "Cash Account": cash,
            "Hedged PnL": hedged_pnl,
            "Unhedged PnL": unhedged_pnl,
            "Transaction Costs": cumulative_costs,
            "Turnover": total_turnover
        })

    df = pd.DataFrame(records)

    return df


# MODEL TEST

if __name__ == "__main__":

    df = dynamic_delta_hedging()

    final = df.iloc[-1]

    print("\n===== CN QUANT LAB =====")
    print("DYNAMIC DELTA HEDGING ENGINE")

    print("\nInitial portfolio:")
    print(df.head().round(4).to_string(index=False))

    print("\n===== FINAL RESULTS =====")

    print(f"Final spot: EUR {final['Spot']:.4f}")

    print(
        f"Hedged PnL: "
        f"EUR {final['Hedged PnL']:.4f}"
    )

    print(
        f"Unhedged PnL: "
        f"EUR {final['Unhedged PnL']:.4f}"
    )

    print(
        f"Transaction costs: "
        f"EUR {final['Transaction Costs']:.4f}"
    )

    print(
        f"Total turnover: "
        f"EUR {final['Turnover']:.4f}"
    )

    assert len(df) == 253
    assert np.isfinite(df.to_numpy()).all()
    assert abs(final["Shares Held"]) < 1e-10
    assert abs(final["Net Delta"]) < 1e-10

    assert np.isclose(
        final["Cash Account"],
        final["Hedged PnL"]
    )

    print("\nPortfolio accounting tests: PASSED")
