# CN Quant Lab
# Advanced Dynamic Delta Hedging Validation

import numpy as np
import pytest

from engines.trading.delta_hedging import (
    dynamic_delta_hedging
)

from engines.pricing.black_scholes import (
    black_scholes
)


# ==========================================
# 1. INVALID MARKET PARAMETERS
# ==========================================

@pytest.mark.parametrize(
    "parameter,value",
    [
        ("S", 0),
        ("S", -100),
        ("K", 0),
        ("K", -100),
        ("T", 0),
        ("T", -1),
        ("sigma", 0),
        ("sigma", -0.20),
    ]
)
def test_invalid_market_parameters(parameter, value):

    with pytest.raises(
        ValueError,
        match="Invalid market parameters"
    ):
        dynamic_delta_hedging(
            **{parameter: value}
        )


# ==========================================
# 2. INVALID HEDGING FREQUENCY
# ==========================================

@pytest.mark.parametrize(
    "parameter,value",
    [
        ("n_steps", 0),
        ("n_steps", -10),
        ("hedge_frequency", 0),
        ("hedge_frequency", -5),
    ]
)
def test_invalid_hedging_frequency(parameter, value):

    with pytest.raises(
        ValueError,
        match="Invalid hedging frequency"
    ):
        dynamic_delta_hedging(
            **{parameter: value}
        )


# ==========================================
# 3. INVALID TRANSACTION COSTS
# ==========================================

@pytest.mark.parametrize(
    "cost",
    [-0.001, -0.01, -1]
)
def test_invalid_transaction_cost(cost):

    with pytest.raises(
        ValueError,
        match="Invalid transaction cost"
    ):
        dynamic_delta_hedging(
            transaction_cost=cost
        )


# ==========================================
# 4. INVALID OPTION TYPES
# ==========================================

@pytest.mark.parametrize(
    "option_type",
    ["invalid", "CALL", "PUT", "", None]
)
def test_invalid_option_type(option_type):

    with pytest.raises(
        ValueError,
        match="Invalid option type"
    ):
        dynamic_delta_hedging(
            option_type=option_type
        )


# ==========================================
# 5. HEDGING FREQUENCY
# ==========================================

@pytest.mark.parametrize(
    "frequency",
    [1, 2, 5, 10, 20, 100]
)
@pytest.mark.parametrize(
    "option_type",
    ["call", "put"]
)
def test_rebalancing_schedule(
    frequency,
    option_type
):

    df = dynamic_delta_hedging(
        n_steps=40,
        hedge_frequency=frequency,
        option_type=option_type
    )

    for i in range(1, len(df) - 1):

        if i % frequency == 0:

            assert df.iloc[i]["Shares Held"] == (
                pytest.approx(
                    df.iloc[i]["Option Delta"]
                )
            )

            assert df.iloc[i]["Net Delta"] == (
                pytest.approx(0)
            )

        else:

            assert df.iloc[i]["Shares Held"] == (
                pytest.approx(
                    df.iloc[i - 1]["Shares Held"]
                )
            )


# ==========================================
# 6. NO INTERMEDIATE REBALANCING
# ==========================================

@pytest.mark.parametrize(
    "option_type",
    ["call", "put"]
)
def test_no_intermediate_rebalancing(option_type):

    df = dynamic_delta_hedging(
        n_steps=20,
        hedge_frequency=100,
        option_type=option_type
    )

    initial_shares = df.iloc[0]["Shares Held"]

    np.testing.assert_allclose(
        df.iloc[:-1]["Shares Held"],
        initial_shares
    )

    assert df.iloc[-1]["Shares Held"] == 0


# ==========================================
# 7. INITIAL PORTFOLIO ACCOUNTING
# ==========================================

@pytest.mark.parametrize(
    "option_type",
    ["call", "put"]
)
@pytest.mark.parametrize(
    "cost",
    [0, 0.001, 0.01]
)
def test_initial_accounting(option_type, cost):

    df = dynamic_delta_hedging(
        option_type=option_type,
        transaction_cost=cost,
        n_steps=20
    )

    first = df.iloc[0]

    premium = first["Option Price"]
    shares = first["Shares Held"]
    spot = first["Spot"]

    expected_cost = abs(shares) * spot * cost

    expected_cash = (
        premium
        - shares * spot
        - expected_cost
    )

    assert first["Cash Account"] == (
        pytest.approx(expected_cash)
    )

    assert first["Transaction Costs"] == (
        pytest.approx(expected_cost)
    )

    assert first["Hedged PnL"] == (
        pytest.approx(-expected_cost)
    )

    assert first["Unhedged PnL"] == 0


# ==========================================
# 8. SELF-FINANCING PORTFOLIO
# ==========================================

@pytest.mark.parametrize(
    "option_type",
    ["call", "put"]
)
@pytest.mark.parametrize(
    "frequency",
    [1, 5, 100]
)
@pytest.mark.parametrize(
    "rate",
    [-0.02, 0, 0.05]
)
def test_self_financing_accounting(
    option_type,
    frequency,
    rate
):

    cost = 0.002
    steps = 30
    maturity = 1

    df = dynamic_delta_hedging(
        option_type=option_type,
        hedge_frequency=frequency,
        transaction_cost=cost,
        n_steps=steps,
        T=maturity,
        r=rate
    )

    dt = maturity / steps

    for i in range(1, len(df) - 1):

        previous = df.iloc[i - 1]
        current = df.iloc[i]

        shares_traded = (
            current["Shares Held"]
            - previous["Shares Held"]
        )

        trade_value = (
            shares_traded * current["Spot"]
        )

        trading_cost = abs(trade_value) * cost

        expected_cash = (
            previous["Cash Account"]
            * np.exp(rate * dt)
            - trade_value
            - trading_cost
        )

        assert current["Cash Account"] == (
            pytest.approx(
                expected_cash,
                abs=1e-10
            )
        )


# ==========================================
# 9. MARK-TO-MARKET RECONCILIATION
# ==========================================

@pytest.mark.parametrize(
    "option_type",
    ["call", "put"]
)
@pytest.mark.parametrize(
    "frequency",
    [1, 5, 50]
)
def test_mark_to_market_reconciliation(
    option_type,
    frequency
):

    df = dynamic_delta_hedging(
        option_type=option_type,
        hedge_frequency=frequency,
        n_steps=30
    )

    expected_pnl = (
        df["Cash Account"]
        + df["Shares Held"] * df["Spot"]
        - df["Option Price"]
    )

    np.testing.assert_allclose(
        df["Hedged PnL"],
        expected_pnl,
        atol=1e-10
    )


# ==========================================
# 10. EXPIRATION AND OPTION SETTLEMENT
# ==========================================

@pytest.mark.parametrize(
    "option_type",
    ["call", "put"]
)
@pytest.mark.parametrize(
    "strike",
    [50, 100, 150]
)
@pytest.mark.parametrize(
    "steps",
    [1, 20]
)
def test_expiration_settlement(
    option_type,
    strike,
    steps
):

    rate = 0.05
    cost = 0.001
    maturity = 1

    df = dynamic_delta_hedging(
        K=strike,
        T=maturity,
        r=rate,
        option_type=option_type,
        n_steps=steps,
        transaction_cost=cost
    )

    previous = df.iloc[-2]
    final = df.iloc[-1]

    final_spot = final["Spot"]

    if option_type == "call":

        payoff = max(
            final_spot - strike,
            0
        )

    else:

        payoff = max(
            strike - final_spot,
            0
        )

    closing_value = (
        previous["Shares Held"] * final_spot
    )

    closing_cost = abs(closing_value) * cost

    expected_cash = (
        previous["Cash Account"]
        * np.exp(rate * maturity / steps)
        + closing_value
        - closing_cost
        - payoff
    )

    assert final["Cash Account"] == (
        pytest.approx(expected_cash)
    )

    assert final["Hedged PnL"] == (
        pytest.approx(expected_cash)
    )

    assert final["Shares Held"] == 0
    assert final["Option Price"] == 0
    assert final["Option Delta"] == 0
    assert final["Net Delta"] == 0


# ==========================================
# 11. UNHEDGED PNL AT MATURITY
# ==========================================

@pytest.mark.parametrize(
    "option_type",
    ["call", "put"]
)
@pytest.mark.parametrize(
    "seed",
    [1, 42, 100]
)
def test_unhedged_terminal_pnl(
    option_type,
    seed
):

    S = 100
    K = 100
    T = 1
    r = 0.05
    sigma = 0.20

    df = dynamic_delta_hedging(
        S=S,
        K=K,
        T=T,
        r=r,
        sigma=sigma,
        option_type=option_type,
        seed=seed
    )

    premium = black_scholes(
        S, K, T, r, sigma, option_type
    )

    final_spot = df.iloc[-1]["Spot"]

    payoff = (
        max(final_spot - K, 0)
        if option_type == "call"
        else max(K - final_spot, 0)
    )

    expected_pnl = (
        premium * np.exp(r * T)
        - payoff
    )

    assert df.iloc[-1]["Unhedged PnL"] == (
        pytest.approx(expected_pnl)
    )


# ==========================================
# 12. TRANSACTION COST RECONCILIATION
# ==========================================

@pytest.mark.parametrize(
    "cost",
    [0, 0.0001, 0.001, 0.01]
)
@pytest.mark.parametrize(
    "frequency",
    [1, 5, 20]
)
def test_cost_turnover_reconciliation(
    cost,
    frequency
):

    df = dynamic_delta_hedging(
        transaction_cost=cost,
        hedge_frequency=frequency,
        n_steps=40
    )

    np.testing.assert_allclose(
        df["Transaction Costs"],
        df["Turnover"] * cost,
        atol=1e-10
    )

    assert (
        df["Transaction Costs"]
        .diff()
        .dropna() >= -1e-10
    ).all()

    assert (
        df["Turnover"]
        .diff()
        .dropna() >= -1e-10
    ).all()


# ==========================================
# 13. FINANCING OF TRANSACTION COSTS
# ==========================================

@pytest.mark.parametrize(
    "option_type",
    ["call", "put"]
)
@pytest.mark.parametrize(
    "rate",
    [-0.02, 0, 0.05]
)
def test_financed_transaction_costs(
    option_type,
    rate
):

    parameters = {
        "option_type": option_type,
        "r": rate,
        "T": 1,
        "n_steps": 40,
        "hedge_frequency": 5,
        "seed": 42
    }

    free = dynamic_delta_hedging(
        **parameters,
        transaction_cost=0
    )

    costly = dynamic_delta_hedging(
        **parameters,
        transaction_cost=0.005
    )

    cumulative_costs = (
        costly["Transaction Costs"].to_numpy()
    )

    individual_costs = np.diff(
        cumulative_costs,
        prepend=0
    )

    remaining_time = (
        1 - costly["Time"].to_numpy()
    )

    financed_costs = np.sum(
        individual_costs
        * np.exp(rate * remaining_time)
    )

    pnl_difference = (
        free.iloc[-1]["Hedged PnL"]
        - costly.iloc[-1]["Hedged PnL"]
    )

    assert pnl_difference == (
        pytest.approx(
            financed_costs,
            abs=1e-9
        )
    )


# ==========================================
# 14. LONG AND SHORT STOCK HEDGES
# ==========================================

@pytest.mark.parametrize(
    "option_type,expected_sign",
    [
        ("call", 1),
        ("put", -1)
    ]
)
def test_initial_hedge_direction(
    option_type,
    expected_sign
):

    df = dynamic_delta_hedging(
        option_type=option_type
    )

    assert np.sign(
        df.iloc[0]["Shares Held"]
    ) == expected_sign
    