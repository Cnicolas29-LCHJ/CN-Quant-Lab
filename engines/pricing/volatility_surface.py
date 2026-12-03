
# CN Quant Lab
# Module 06 - Volatility Surface Engine

import numpy as np
import pandas as pd

from engines.pricing.black_scholes import black_scholes
from engines.pricing.implied_volatility import implied_volatility


def generate_volatility_surface(
    S=100,
    r=0.05,
    base_vol=0.20,
    skew=-0.15,
    curvature=0.40,
    term_structure=0.025
):

    moneyness = np.linspace(0.75, 1.25, 31)

    maturities = np.array([
        0.0833, 0.1667, 0.25,
        0.50, 0.75, 1.00,
        1.50, 2.00, 3.00
    ])

    records = []

    for T in maturities:

        for m in moneyness:

            K = S * m

            # Synthetic volatility model

            log_m = np.log(m)

            true_vol = (
                base_vol
                + skew * log_m
                + curvature * log_m**2
                + term_structure * np.sqrt(T)
            )

            true_vol = max(true_vol, 0.01)

            # Use out-of-the-money options
            # relative to the forward price

            forward = S * np.exp(r * T)

            option_type = (
                "put" if K < forward else "call"
            )

            # Generate synthetic option premium

            market_price = black_scholes(
                S, K, T, r,
                true_vol, option_type
            )

            # Recover implied volatility

            try:

                iv = implied_volatility(
                    market_price,
                    S, K, T, r,
                    option_type
                )

            except ValueError:

                iv = np.nan

            records.append({
                "Maturity": T,
                "Strike": K,
                "Moneyness": m,
                "Option Type": option_type,
                "Synthetic Price": market_price,
                "Original Volatility": true_vol,
                "Implied Volatility": iv,
                "Recovery Error": abs(
                    iv - true_vol
                )
            })

    return pd.DataFrame(records)


# MODEL VALIDATION

if __name__ == "__main__":

    df = generate_volatility_surface()

    print("\n===== CN QUANT LAB =====")
    print("VOLATILITY SURFACE ENGINE")

    print("\nFirst observations:")
    print(df.head().to_string(index=False))

    print(f"\nTotal options: {len(df)}")

    valid = df["Implied Volatility"].notna().sum()

    print(f"Successful inversions: {valid}")

    print(
        f"Minimum IV: "
        f"{df['Implied Volatility'].min():.2%}"
    )

    print(
        f"Maximum IV: "
        f"{df['Implied Volatility'].max():.2%}"
    )

    print(
        f"Maximum recovery error: "
        f"{df['Recovery Error'].max():.12f}"
    )

    assert valid == len(df)
    assert df["Recovery Error"].max() < 1e-6

    print("\nVolatility surface validation: PASSED")
