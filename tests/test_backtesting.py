
import numpy as np
import pandas as pd
import pytest

from engines.trading.backtesting import (
    generate_signals,
    performance_statistics,
    run_backtest
)


# ==========================================
# SHARED PARAMETERS
# ==========================================

CAPITAL = 10000
TRADING_DAYS = 252

STRATEGIES = [
    "Buy & Hold",
    "Moving Average Crossover",
    "Momentum",
    "Mean Reversion",
    "Volatility Targeting"
]


# ==========================================
# SYNTHETIC MARKET DATA
# ==========================================

@pytest.fixture(scope="module")
def prices():

    rng = np.random.default_rng(42)

    returns = rng.normal(
        0.0003, 0.015, 600
    )

    values = 100 * np.exp(
        np.cumsum(returns)
    )

    return pd.Series(
        values,
        index=pd.bdate_range(
            "2020-01-01",
            periods=len(values)
        )
    )


@pytest.fixture(scope="module")
def backtest(prices):

    return run_backtest(
        prices,
        strategy="Moving Average Crossover",
        initial_capital=CAPITAL,
        transaction_cost=0.001
    )


# ==========================================
# PERFORMANCE STATISTICS
# ==========================================

def test_initial_capital():

    stats = performance_statistics(
        [0.01, 0.02],
        initial_capital=CAPITAL
    )

    assert stats["Initial Capital"] == CAPITAL


def test_final_capital():

    returns = np.array([
        0.10, -0.05, 0.03
    ])

    stats = performance_statistics(returns)

    expected = CAPITAL * np.prod(
        1 + returns
    )

    assert stats["Final Capital"] == pytest.approx(
        expected
    )


def test_total_return():

    returns = np.array([
        0.10, -0.05, 0.03
    ])

    stats = performance_statistics(returns)

    expected = np.prod(1 + returns) - 1

    assert stats["Total Return"] == pytest.approx(
        expected
    )


def test_cagr():

    returns = np.full(252, 0.001)

    stats = performance_statistics(returns)

    expected = 1.001**252 - 1

    assert stats["CAGR"] == pytest.approx(
        expected
    )


def test_annualized_volatility():

    returns = np.array([
        0.01, -0.02, 0.03, -0.01
    ])

    stats = performance_statistics(returns)

    expected = (
        np.std(returns, ddof=1)
        * np.sqrt(252)
    )

    assert stats["Annualized Volatility"] == pytest.approx(
        expected
    )


def test_sharpe_ratio():

    returns = np.array([
        0.01, -0.02, 0.03, 0.01
    ])

    stats = performance_statistics(
        returns,
        risk_free_rate=0.03
    )

    daily_rf = 1.03**(1 / 252) - 1

    expected = (
        np.mean(returns - daily_rf)
        / np.std(returns, ddof=1)
        * np.sqrt(252)
    )

    assert stats["Sharpe Ratio"] == pytest.approx(
        expected
    )


def test_sortino_ratio():

    returns = np.array([
        0.01, -0.02, 0.03, -0.01
    ])

    stats = performance_statistics(returns)

    downside = np.minimum(returns, 0)

    deviation = (
        np.sqrt(np.mean(downside**2))
        * np.sqrt(252)
    )

    expected = (
        np.mean(returns) * 252
        / deviation
    )

    assert stats["Sortino Ratio"] == pytest.approx(
        expected
    )


def test_maximum_drawdown():

    stats = performance_statistics(
        [0.10, -0.20, 0.10]
    )

    assert stats["Maximum Drawdown"] == pytest.approx(
        -0.20
    )


def test_initial_loss_drawdown():

    stats = performance_statistics(
        [-0.10, 0.02]
    )

    assert stats["Maximum Drawdown"] == pytest.approx(
        -0.10
    )


def test_calmar_ratio():

    stats = performance_statistics(
        [0.10, -0.05, 0.03]
    )

    expected = (
        stats["CAGR"]
        / abs(stats["Maximum Drawdown"])
    )

    assert stats["Calmar Ratio"] == pytest.approx(
        expected
    )


def test_positive_days():

    stats = performance_statistics(
        [0.01, -0.02, 0, 0.03]
    )

    assert stats["Positive Days"] == pytest.approx(
        0.50
    )


def test_best_day():

    stats = performance_statistics(
        [0.01, -0.02, 0.03]
    )

    assert stats["Best Day"] == pytest.approx(
        0.03
    )


def test_worst_day():

    stats = performance_statistics(
        [0.01, -0.02, 0.03]
    )

    assert stats["Worst Day"] == pytest.approx(
        -0.02
    )


def test_observation_count():

    stats = performance_statistics(
        [0.01, 0.02, 0.03]
    )

    assert stats["Observations"] == 3


def test_zero_returns():

    stats = performance_statistics(
        np.zeros(100)
    )

    assert stats["Final Capital"] == CAPITAL
    assert stats["Total Return"] == 0
    assert stats["Maximum Drawdown"] == 0
    assert np.isnan(stats["Sharpe Ratio"])


# ==========================================
# ALL TRADING STRATEGIES
# ==========================================

@pytest.mark.parametrize(
    "strategy", STRATEGIES
)
def test_all_strategies_run(prices, strategy):

    result = run_backtest(
        prices,
        strategy=strategy
    )

    assert len(result["history"]) == len(prices) - 1


@pytest.mark.parametrize(
    "strategy", STRATEGIES
)
def test_finite_strategy_returns(prices, strategy):

    result = run_backtest(
        prices,
        strategy=strategy
    )

    assert np.isfinite(
        result["history"]["Strategy Return"]
    ).all()


@pytest.mark.parametrize(
    "strategy", STRATEGIES
)
def test_positive_equity(prices, strategy):

    result = run_backtest(
        prices,
        strategy=strategy
    )

    assert (
        result["history"]["Strategy Equity"] > 0
    ).all()


@pytest.mark.parametrize(
    "strategy", STRATEGIES
)
def test_long_only_exposure(prices, strategy):

    result = run_backtest(
        prices,
        strategy=strategy,
        allow_short=False,
        max_leverage=1.0
    )

    positions = result["history"]["Position"]

    assert (positions >= -1e-10).all()
    assert (positions <= 1 + 1e-10).all()


# ==========================================
# LOOK-AHEAD BIAS
# ==========================================

@pytest.mark.parametrize(
    "strategy", STRATEGIES
)
def test_signal_execution_lag(prices, strategy):

    signals = generate_signals(
        prices,
        strategy=strategy
    )

    result = run_backtest(
        prices,
        strategy=strategy
    )

    expected = signals.shift(1).fillna(0)

    actual = result["history"]["Position"]

    assert np.allclose(
        actual,
        expected.loc[actual.index]
    )


@pytest.mark.parametrize(
    "strategy", STRATEGIES
)
def test_future_independence(prices, strategy):

    modified = prices.copy()

    modified.iloc[400:] *= 3

    original = generate_signals(
        prices,
        strategy=strategy
    )

    changed = generate_signals(
        modified,
        strategy=strategy
    )

    assert np.allclose(
        original.iloc[:400],
        changed.iloc[:400],
        equal_nan=True
    )


@pytest.mark.parametrize(
    "strategy", STRATEGIES
)
def test_truncated_data_independence(
    prices, strategy
):

    full = generate_signals(
        prices,
        strategy=strategy
    )

    truncated = generate_signals(
        prices.iloc[:400],
        strategy=strategy
    )

    assert np.allclose(
        full.iloc[:400],
        truncated,
        equal_nan=True
    )


# ==========================================
# BUY AND HOLD BENCHMARK
# ==========================================

def test_buy_hold_without_costs(prices):

    result = run_backtest(
        prices,
        strategy="Buy & Hold",
        transaction_cost=0
    )

    expected = (
        CAPITAL
        * prices.iloc[-1]
        / prices.iloc[0]
    )

    assert result["strategy_statistics"][
        "Final Capital"
    ] == pytest.approx(expected)


def test_buy_hold_benchmark_consistency(prices):

    result = run_backtest(
        prices,
        strategy="Buy & Hold",
        transaction_cost=0.001
    )

    history = result["history"]

    assert np.allclose(
        history["Strategy Equity"],
        history["Benchmark Equity"]
    )


# ==========================================
# TRANSACTION COSTS
# ==========================================

def test_nonnegative_turnover(backtest):

    assert (
        backtest["history"]["Turnover"] >= 0
    ).all()


def test_nonnegative_transaction_costs(backtest):

    assert (
        backtest["history"]["Transaction Cost"] >= 0
    ).all()


def test_transaction_cost_formula(backtest):

    history = backtest["history"]

    expected = history["Turnover"] * 0.001

    assert np.allclose(
        history["Transaction Cost"],
        expected
    )


def test_zero_transaction_costs(prices):

    result = run_backtest(
        prices,
        transaction_cost=0
    )

    assert np.allclose(
        result["history"]["Transaction Cost"],
        0
    )


def test_costs_reduce_performance(prices):

    free = run_backtest(
        prices,
        transaction_cost=0
    )

    costly = run_backtest(
        prices,
        transaction_cost=0.005
    )

    assert costly["strategy_statistics"][
        "Final Capital"
    ] <= free["strategy_statistics"][
        "Final Capital"
    ]


def test_transaction_cost_amount(backtest):

    history = backtest["history"]

    previous_equity = (
        history["Strategy Equity"]
        .shift(1)
        .fillna(CAPITAL)
    )

    expected = (
        previous_equity
        * history["Transaction Cost"]
    )

    assert np.allclose(
        history["Transaction Cost Amount"],
        expected
    )


def test_cumulative_costs(backtest):

    history = backtest["history"]

    expected = (
        history["Transaction Cost Amount"]
        .cumsum()
    )

    assert np.allclose(
        history["Cumulative Costs"],
        expected
    )


def test_total_cost_reconciliation(backtest):

    history = backtest["history"]

    total = backtest["strategy_statistics"][
        "Total Transaction Costs"
    ]

    assert total == pytest.approx(
        history["Transaction Cost Amount"].sum()
    )


# ==========================================
# PORTFOLIO ACCOUNTING
# ==========================================

def test_net_return_reconciliation(backtest):

    history = backtest["history"]

    expected = (
        history["Gross Strategy Return"]
        - history["Transaction Cost"]
    )

    assert np.allclose(
        history["Strategy Return"],
        expected
    )


def test_equity_reconciliation(backtest):

    history = backtest["history"]

    expected = CAPITAL * (
        1 + history["Strategy Return"]
    ).cumprod()

    assert np.allclose(
        history["Strategy Equity"],
        expected
    )


def test_final_capital_reconciliation(backtest):

    history = backtest["history"]

    assert backtest["strategy_statistics"][
        "Final Capital"
    ] == pytest.approx(
        history["Strategy Equity"].iloc[-1]
    )


def test_drawdown_nonpositive(backtest):

    assert (
        backtest["history"]["Strategy Drawdown"]
        <= 1e-10
    ).all()


def test_drawdown_reconciliation(backtest):

    history = backtest["history"]

    expected = (
        history["Strategy Equity"]
        / history["Strategy Equity"]
        .cummax()
        .clip(lower=CAPITAL)
        - 1
    )

    assert np.allclose(
        history["Strategy Drawdown"],
        expected
    )


def test_max_drawdown_reconciliation(backtest):

    assert backtest["strategy_statistics"][
        "Maximum Drawdown"
    ] == pytest.approx(
        backtest["history"][
            "Strategy Drawdown"
        ].min()
    )


def test_total_turnover(backtest):

    assert backtest["strategy_statistics"][
        "Total Turnover"
    ] == pytest.approx(
        backtest["history"]["Turnover"].sum()
    )


def test_rebalancing_events(backtest):

    expected = (
        backtest["history"]["Turnover"] > 1e-10
    ).sum()

    assert backtest["strategy_statistics"][
        "Rebalancing Events"
    ] == expected


def test_average_gross_exposure(backtest):

    expected = (
        backtest["history"]["Position"]
        .abs()
        .mean()
    )

    assert backtest["strategy_statistics"][
        "Average Gross Exposure"
    ] == pytest.approx(expected)


# ==========================================
# RISK-FREE CASH ACCOUNT
# ==========================================

def test_gross_return_with_cash(prices):

    result = run_backtest(
        prices,
        risk_free_rate=0.05
    )

    history = result["history"]

    daily_rf = 1.05**(1 / 252) - 1

    expected = (
        history["Position"]
        * history["Market Return"]
        + (1 - history["Position"])
        * daily_rf
    )

    assert np.allclose(
        history["Gross Strategy Return"],
        expected
    )


# ==========================================
# ROLLING SHARPE
# ==========================================

def test_rolling_sharpe_warmup(backtest):

    history = backtest["history"]

    assert history[
        "Rolling Sharpe 60D"
    ].iloc[:59].isna().all()


def test_rolling_sharpe_formula(backtest):

    history = backtest["history"]

    returns = history["Strategy Return"]

    expected = (
        returns.rolling(60).mean()
        / returns.rolling(60)
        .std()
        .replace(0, np.nan)
        * np.sqrt(252)
    )

    assert np.allclose(
        history["Rolling Sharpe 60D"],
        expected,
        equal_nan=True
    )


# ==========================================
# OUTPUT STRUCTURE
# ==========================================

def test_output_keys(backtest):

    assert set(backtest) == {
        "history",
        "strategy_statistics",
        "benchmark_statistics",
        "comparison"
    }


def test_comparison_columns(backtest):

    assert set(
        backtest["comparison"].columns
    ) == {
        "Strategy",
        "Benchmark"
    }


def test_chronological_order(backtest):

    assert backtest[
        "history"
    ].index.is_monotonic_increasing


def test_unique_timestamps(backtest):

    assert backtest["history"].index.is_unique


# ==========================================
# INPUT VALIDATION
# ==========================================

@pytest.mark.parametrize(
    "capital", [0, -10000]
)
def test_invalid_capital(prices, capital):

    with pytest.raises(ValueError):

        run_backtest(
            prices,
            initial_capital=capital
        )


@pytest.mark.parametrize(
    "cost", [-0.01, 1, 1.5]
)
def test_invalid_transaction_cost(prices, cost):

    with pytest.raises(ValueError):

        run_backtest(
            prices,
            transaction_cost=cost
        )


@pytest.mark.parametrize(
    "rate", [-1, -1.5]
)
def test_invalid_risk_free_rate(prices, rate):

    with pytest.raises(ValueError):

        run_backtest(
            prices,
            risk_free_rate=rate
        )


def test_insufficient_prices():

    with pytest.raises(ValueError):

        run_backtest([100, 101])


def test_duplicate_timestamps():

    prices = pd.Series(
        [100, 101, 102, 103],
        index=[1, 2, 2, 3]
    )

    with pytest.raises(ValueError):

        run_backtest(prices)


def test_nonfinite_prices():

    with pytest.raises(ValueError):

        run_backtest(
            [100, 101, np.inf, 103]
        )


def test_insufficient_return_observations():

    with pytest.raises(ValueError):

        performance_statistics([0.01])


def test_insolvent_portfolio():

    with pytest.raises(ValueError):

        performance_statistics(
            [0.01, -1.0, 0.02]
        )


def test_nonfinite_returns():

    with pytest.raises(ValueError):

        performance_statistics(
            [0.01, np.inf, 0.02]
        )
