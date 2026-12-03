
# CN Quant Lab
# Module 10 - Stress Testing Engine

import numpy as np
import pandas as pd

from engines.risk.portfolio_risk import portfolio_value
from engines.trading.option_strategies import build_strategy


# SINGLE SCENARIO REVALUATION

def stress_test(
    legs,
    S=100,
    T=1,
    r=0.05,
    sigma=0.20,
    spot_shock=0.0,
    vol_shock=0.0,
    rate_shock=0.0,
    days_elapsed=0
):

    if min(S, T, sigma) <= 0:
        raise ValueError("Invalid market parameters.")

    if spot_shock <= -1:
        raise ValueError("Spot shock must exceed -100%.")

    if days_elapsed < 0:
        raise ValueError("Invalid time shock.")

    if days_elapsed / 365 > T:
        raise ValueError("Time shock exceeds maturity.")

    shocked_S = S * (1 + spot_shock)

    shocked_sigma = sigma + vol_shock

    if shocked_sigma <= 0:
        raise ValueError("Shocked volatility must be positive.")

    shocked_r = r + rate_shock

    shocked_T = max(
        T - days_elapsed / 365,
        0
    )

    initial_value = portfolio_value(
        legs, S, T, r, sigma
    )

    stressed_value = portfolio_value(
        legs,
        shocked_S,
        shocked_T,
        shocked_r,
        shocked_sigma
    )

    pnl = stressed_value - initial_value

    return {
        "Initial Value": initial_value,
        "Stressed Value": stressed_value,
        "PnL": pnl,
        "Loss": -pnl,
        "Spot": shocked_S,
        "Volatility": shocked_sigma,
        "Interest Rate": shocked_r,
        "Remaining Maturity": shocked_T
    }


# HYPOTHETICAL CRISIS SCENARIOS
# Stylised shocks, not historical calibrations

def predefined_scenarios():

    return {

        "Base Case": {
            "spot_shock": 0.0,
            "vol_shock": 0.0,
            "rate_shock": 0.0,
            "days_elapsed": 0
        },

        "2008 Financial Crisis Inspired": {
            "spot_shock": -0.40,
            "vol_shock": 0.40,
            "rate_shock": -0.02,
            "days_elapsed": 0
        },

        "COVID-19 Crash Inspired": {
            "spot_shock": -0.30,
            "vol_shock": 0.50,
            "rate_shock": -0.01,
            "days_elapsed": 0
        },

        "2022 Rate Shock Inspired": {
            "spot_shock": -0.20,
            "vol_shock": 0.15,
            "rate_shock": 0.03,
            "days_elapsed": 0
        },

        "Market Rally": {
            "spot_shock": 0.20,
            "vol_shock": -0.05,
            "rate_shock": 0.005,
            "days_elapsed": 0
        },

        "Volatility Explosion": {
            "spot_shock": 0.0,
            "vol_shock": 0.40,
            "rate_shock": 0.0,
            "days_elapsed": 0
        },

        "Flash Crash": {
            "spot_shock": -0.15,
            "vol_shock": 0.30,
            "rate_shock": 0.0,
            "days_elapsed": 0
        },

        "Rate Hike": {
            "spot_shock": 0.0,
            "vol_shock": 0.0,
            "rate_shock": 0.02,
            "days_elapsed": 0
        },

        "Rate Cut": {
            "spot_shock": 0.0,
            "vol_shock": 0.0,
            "rate_shock": -0.02,
            "days_elapsed": 0
        },

        "Volatility Crush": {
            "spot_shock": 0.0,
            "vol_shock": -0.10,
            "rate_shock": 0.0,
            "days_elapsed": 0
        }
    }


# MULTIPLE SCENARIO ANALYSIS

def run_scenario_analysis(
    legs,
    S=100,
    T=1,
    r=0.05,
    sigma=0.20
):

    records = []

    for name, shocks in predefined_scenarios().items():

        try:

            result = stress_test(
                legs,
                S=S,
                T=T,
                r=r,
                sigma=sigma,
                **shocks
            )

            records.append({
                "Scenario": name,
                "Spot Shock (%)":
                    shocks["spot_shock"] * 100,
                "Volatility Shock (pp)":
                    shocks["vol_shock"] * 100,
                "Rate Shock (bps)":
                    shocks["rate_shock"] * 10000,
                "Days Elapsed":
                    shocks["days_elapsed"],
                "Stressed Value":
                    result["Stressed Value"],
                "PnL":
                    result["PnL"],
                "Status": "Valid"
            })

        except ValueError as error:

            records.append({
                "Scenario": name,
                "Spot Shock (%)":
                    shocks["spot_shock"] * 100,
                "Volatility Shock (pp)":
                    shocks["vol_shock"] * 100,
                "Rate Shock (bps)":
                    shocks["rate_shock"] * 10000,
                "Days Elapsed":
                    shocks["days_elapsed"],
                "Stressed Value": np.nan,
                "PnL": np.nan,
                "Status": str(error)
            })

    return pd.DataFrame(records)


# TWO-DIMENSIONAL STRESS MATRIX

def stress_matrix(
    legs,
    S=100,
    T=1,
    r=0.05,
    sigma=0.20,
    spot_shocks=None,
    vol_shocks=None,
    rate_shock=0.0,
    days_elapsed=0
):

    if spot_shocks is None:

        spot_shocks = np.linspace(
            -0.40, 0.40, 17
        )

    if vol_shocks is None:

        vol_shocks = np.linspace(
            -0.10, 0.40, 11
        )

    records = []

    for vol_shock in vol_shocks:

        for spot_shock in spot_shocks:

            try:

                result = stress_test(
                    legs,
                    S=S,
                    T=T,
                    r=r,
                    sigma=sigma,
                    spot_shock=spot_shock,
                    vol_shock=vol_shock,
                    rate_shock=rate_shock,
                    days_elapsed=days_elapsed
                )

                pnl = result["PnL"]

            except ValueError:

                pnl = np.nan

            records.append({
                "Spot Shock (%)":
                    round(spot_shock * 100, 8),
                "Volatility Shock (pp)":
                    round(vol_shock * 100, 8),
                "PnL": pnl
            })

    return pd.DataFrame(records)


# INDIVIDUAL RISK FACTOR ATTRIBUTION

def stress_attribution(
    legs,
    S=100,
    T=1,
    r=0.05,
    sigma=0.20,
    spot_shock=0.0,
    vol_shock=0.0,
    rate_shock=0.0,
    days_elapsed=0
):

    factors = {
        "Spot Effect": {
            "spot_shock": spot_shock
        },
        "Volatility Effect": {
            "vol_shock": vol_shock
        },
        "Interest Rate Effect": {
            "rate_shock": rate_shock
        },
        "Time Decay Effect": {
            "days_elapsed": days_elapsed
        }
    }

    records = []

    individual_total = 0.0

    for name, shock in factors.items():

        result = stress_test(
            legs,
            S=S,
            T=T,
            r=r,
            sigma=sigma,
            **shock
        )

        pnl = result["PnL"]

        individual_total += pnl

        records.append({
            "Risk Factor": name,
            "PnL Contribution": pnl
        })

    combined = stress_test(
        legs,
        S=S,
        T=T,
        r=r,
        sigma=sigma,
        spot_shock=spot_shock,
        vol_shock=vol_shock,
        rate_shock=rate_shock,
        days_elapsed=days_elapsed
    )

    interaction = (
        combined["PnL"] - individual_total
    )

    records.append({
        "Risk Factor": "Interaction Effects",
        "PnL Contribution": interaction
    })

    return pd.DataFrame(records)


# MODEL VALIDATION

if __name__ == "__main__":

    print("\n===== CN QUANT LAB =====")
    print("STRESS TESTING ENGINE")

    legs = build_strategy(
        "Long Straddle",
        100
    )

    legs = [
        (kind, K, qty * 100)
        for kind, K, qty in legs
    ]

    scenarios = run_scenario_analysis(legs)

    print("\n===== SCENARIO ANALYSIS =====")

    print(
        scenarios.round(4).to_string(index=False)
    )

    matrix = stress_matrix(legs)

    print("\n===== STRESS MATRIX =====")

    print(
        matrix.pivot(
            index="Volatility Shock (pp)",
            columns="Spot Shock (%)",
            values="PnL"
        ).round(2).to_string()
    )

    attribution = stress_attribution(
        legs,
        spot_shock=-0.20,
        vol_shock=0.15,
        rate_shock=0.01,
        days_elapsed=10
    )

    print("\n===== RISK ATTRIBUTION =====")

    print(
        attribution.round(4).to_string(index=False)
    )

    # TEST 1 - ZERO SHOCK

    base = stress_test(legs)

    assert np.isclose(
        base["PnL"], 0
    )

    # TEST 2 - LINEAR STOCK EXPOSURE

    stock = [("stock", 100, 100)]

    stock_result = stress_test(
        stock,
        spot_shock=-0.20
    )

    assert np.isclose(
        stock_result["PnL"],
        -2000
    )

    # TEST 3 - POSITIVE VEGA

    vol_result = stress_test(
        legs,
        vol_shock=0.10
    )

    assert vol_result["PnL"] > 0

    # TEST 4 - ATTRIBUTION RECONCILIATION

    combined = stress_test(
        legs,
        spot_shock=-0.20,
        vol_shock=0.15,
        rate_shock=0.01,
        days_elapsed=10
    )

    assert np.isclose(
        attribution["PnL Contribution"].sum(),
        combined["PnL"]
    )

    # TEST 5 - MATRIX DIMENSIONS

    assert len(matrix) == 187

    print("\nStress testing validation tests: PASSED")
