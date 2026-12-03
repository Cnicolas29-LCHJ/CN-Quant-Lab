# CN Quant Lab
# Advanced Backtesting Validation

import numpy as np
import pandas as pd
import pytest

from engines.trading.backtesting import (
    STRATEGIES,
    generate_signals,
    performance_statistics,
    run_backtest,
    compare_strategies,
)


# ==================================================
# TEST DATA
# ==================================================

@pytest.fixture
def prices():

    rng = np.random.default_rng(42)

    returns = rng.normal(
        0.0003, 0.012, 300
    )

    return pd.Series(
        100 * np.cumprod(1 + returns),
        index=pd.bdate_range(
            "2024-01-01",
            periods=300
        )
    )


# ==================================================
# INPUT VALIDATION
# ==================================================

@pytest.mark.parametrize(
    "values",
    [
        [],
        [0, 100, 110],
        [-10, 100, 110],
        [100, 0, 110],
        [100, 110, -1],
    ]
)
def test_invalid_prices(values):

    with pytest.raises(
        ValueError,
        match="Prices must be positive"
    ):
        generate_signals(values)


def test_unknown_strategy():

    with pytest.raises(
        ValueError,
        match="Unknown strategy"
    ):
        generate_signals(
            [100, 101, 102],
            strategy="Unknown"
        )


@pytest.mark.parametrize(
    "parameter",
    [
        "fast_window",
        "slow_window",
        "momentum_window",
        "mean_window",
        "volatility_window",
    ]
)
@pytest.mark.parametrize(
    "value", [0, 1, -1]
)
def test_invalid_rolling_windows(
    prices, parameter, value
):

    with pytest.raises(
        ValueError,
        match="Rolling windows"
    ):
        generate_signals(
            prices,
            **{parameter: value}
        )


@pytest.mark.parametrize(
    "fast, slow",
    [(20, 20), (50, 20), (100, 50)]
)
def test_invalid_window_order(
    prices, fast, slow
):

    with pytest.raises(
        ValueError,
        match="Fast window"
    ):
        generate_signals(
            prices,
            fast_window=fast,
            slow_window=slow
        )


@pytest.mark.parametrize(
    "parameter",
    ["max_leverage", "target_volatility"]
)
@pytest.mark.parametrize(
    "value", [0, -0.1, -1]
)
def test_invalid_leverage_and_target(
    prices, parameter, value
):

    with pytest.raises(
        ValueError,
        match="Leverage and volatility"
    ):
        generate_signals(
            prices,
            **{parameter: value}
        )


@pytest.mark.parametrize(
    "value", [0, -1, -2]
)
def test_invalid_zscore(prices, value):

    with pytest.raises(
        ValueError,
        match="Entry z-score"
    ):
        generate_signals(
            prices,
            entry_zscore=value
        )


# ==================================================
# MEAN REVERSION
# ==================================================

def test_mean_reversion_short_entry():

    prices = pd.Series(
        [100, 100, 100, 130]
    )

    signals = generate_signals(
        prices,
        strategy="Mean Reversion",
        mean_window=3,
        entry_zscore=0.8,
        allow_short=True
    )

    assert signals.iloc[-1] == -1


def test_mean_reversion_short_exit():

    prices = pd.Series(
        [100, 100, 100, 130, 90]
    )

    signals = generate_signals(
        prices,
        strategy="Mean Reversion",
        mean_window=3,
        entry_zscore=0.8,
        allow_short=True
    )

    assert signals.iloc[3] == -1
    assert signals.iloc[4] == 0


def test_mean_reversion_long_entry():

    prices = pd.Series(
        [100, 100, 100, 70]
    )

    signals = generate_signals(
        prices,
        strategy="Mean Reversion",
        mean_window=3,
        entry_zscore=0.8
    )

    assert signals.iloc[-1] == 1


def test_mean_reversion_long_exit():

    prices = pd.Series(
        [100, 100, 100, 70, 120]
    )

    signals = generate_signals(
        prices,
        strategy="Mean Reversion",
        mean_window=3,
        entry_zscore=0.8
    )

    assert signals.iloc[3] == 1
    assert signals.iloc[4] == 0


def test_mean_reversion_no_short():

    prices = pd.Series(
        [100, 100, 100, 130]
    )

    signals = generate_signals(
        prices,
        strategy="Mean Reversion",
        mean_window=3,
        entry_zscore=0.8,
        allow_short=False
    )

    assert signals.iloc[-1] == 0


def test_mean_reversion_constant_prices():

    signals = generate_signals(
        [100] * 100,
        strategy="Mean Reversion"
    )

    assert (signals == 0).all()


# ==================================================
# VOLATILITY TARGETING
# ==================================================

@pytest.mark.parametrize(
    "leverage", [0.5, 1.0, 2.0, 3.0]
)
def test_volatility_targeting_limits(
    prices, leverage
):

    signals = generate_signals(
        prices,
        strategy="Volatility Targeting",
        max_leverage=leverage
    )

    assert (signals >= 0).all()
    assert (signals <= leverage).all()


def test_volatility_targeting_zero_vol():

    signals = generate_signals(
        [100] * 100,
        strategy="Volatility Targeting"
    )

    assert (signals == 0).all()


def test_volatility_targeting_formula(prices):

    signals = generate_signals(
        prices,
        strategy="Volatility Targeting",
        target_volatility=0.15,
        volatility_window=20,
        max_leverage=2
    )

    sample = prices.pct_change().iloc[-20:]

    realized_vol = (
        np.std(sample, ddof=1)
        * np.sqrt(252)
    )

    expected = min(
        0.15 / realized_vol,
        2
    )

    assert signals.iloc[-1] == pytest.approx(
        expected
    )


# ==================================================
# SHORT EXPOSURE
# ==================================================

@pytest.mark.parametrize(
    "strategy",
    ["Moving Average Crossover", "Momentum"]
)
def test_short_in_declining_market(strategy):

    prices = np.linspace(150, 50, 100)

    signals = generate_signals(
        prices,
        strategy=strategy,
        allow_short=True
    )

    assert signals.iloc[-1] == -1


@pytest.mark.parametrize(
    "strategy",
    ["Moving Average Crossover", "Momentum"]
)
def test_long_only_declining_market(strategy):

    prices = np.linspace(150, 50, 100)

    signals = generate_signals(
        prices,
        strategy=strategy,
        allow_short=False
    )

    assert signals.iloc[-1] == 0


# ==================================================
# PORTFOLIO INSOLVENCY
# ==================================================

def test_short_portfolio_insolvency():

    prices = [
        100, 90, 80, 250, 260
    ]

    with pytest.raises(
        ValueError,
        match="Portfolio insolvency"
    ):
        run_backtest(
            prices,
            strategy="Momentum",
            momentum_window=2,
            allow_short=True,
            transaction_cost=0
        )


def test_benchmark_insolvency():

    with pytest.raises(
        ValueError,
        match="Portfolio insolvency"
    ):
        run_backtest(
            [100, 1, 2],
            strategy="Momentum",
            transaction_cost=0.02
        )


# ==================================================
# PERFORMANCE METRICS
# ==================================================

def test_exact_compounded_return():

    result = performance_statistics(
        [0.10, -0.10],
        initial_capital=10000
    )

    assert result["Final Capital"] == pytest.approx(
        9900
    )

    assert result["Total Return"] == pytest.approx(
        -0.01
    )


def test_exact_maximum_drawdown():

    result = performance_statistics(
        [0.10, -0.20, 0.05]
    )

    assert result["Maximum Drawdown"] == pytest.approx(
        -0.20
    )


def test_drawdown_from_initial_capital():

    result = performance_statistics(
        [-0.10, 0.05]
    )

    assert result["Maximum Drawdown"] == pytest.approx(
        -0.10
    )


def test_zero_volatility_sharpe():

    result = performance_statistics(
        [0.01] * 20
    )

    assert np.isnan(result["Sharpe Ratio"])


def test_no_downside_sortino():

    result = performance_statistics(
        [0.01, 0.02, 0.03]
    )

    assert np.isnan(result["Sortino Ratio"])


def test_no_drawdown_calmar():

    result = performance_statistics(
        [0.01, 0.02, 0.03]
    )

    assert np.isnan(result["Calmar Ratio"])


def test_exact_sharpe_ratio():

    returns = np.array(
        [0.01, -0.02, 0.03, 0.005]
    )

    result = performance_statistics(
        returns,
        risk_free_rate=0
    )

    expected = (
        returns.mean()
        / returns.std(ddof=1)
        * np.sqrt(252)
    )

    assert result["Sharpe Ratio"] == pytest.approx(
        expected
    )


def test_exact_sortino_ratio():

    returns = np.array(
        [0.01, -0.02, 0.03, -0.01]
    )

    result = performance_statistics(returns)

    downside = np.minimum(returns, 0)

    deviation = (
        np.sqrt(np.mean(downside ** 2))
        * np.sqrt(252)
    )

    expected = (
        returns.mean() * 252
        / deviation
    )

    assert result["Sortino Ratio"] == pytest.approx(
        expected
    )


# ==================================================
# MULTI-STRATEGY COMPARISON
# ==================================================

def test_compare_all_strategies(prices):

    stats, curves = compare_strategies(
        prices,
        transaction_cost=0.001
    )

    assert list(stats.index) == STRATEGIES
    assert list(curves.columns) == STRATEGIES

    assert len(stats) == 5
    assert len(curves) == len(prices) - 1

    assert np.isfinite(
        curves.to_numpy()
    ).all()


@pytest.mark.parametrize(
    "strategy", STRATEGIES
)
def test_comparison_reconciliation(
    prices, strategy
):

    stats, curves = compare_strategies(
        prices,
        initial_capital=25000,
        transaction_cost=0.002,
        risk_free_rate=0.03
    )

    individual = run_backtest(
        prices,
        strategy=strategy,
        initial_capital=25000,
        transaction_cost=0.002,
        risk_free_rate=0.03
    )

    np.testing.assert_allclose(
        curves[strategy],
        individual["history"]["Strategy Equity"]
    )

    assert stats.loc[
        strategy, "Final Capital"
    ] == pytest.approx(
        individual[
            "strategy_statistics"
        ]["Final Capital"]
    )


@pytest.mark.parametrize(
    "capital", [1000, 10000, 100000]
)
def test_comparison_capital_reconciliation(
    prices, capital
):

    stats, curves = compare_strategies(
        prices,
        initial_capital=capital
    )

    np.testing.assert_allclose(
        stats["Final Capital"].to_numpy(),
        curves.iloc[-1].to_numpy()
    )


# ==================================================
# FUTURE DATA INDEPENDENCE
# ==================================================

@pytest.mark.parametrize(
    "strategy", STRATEGIES
)
@pytest.mark.parametrize(
    "allow_short", [True, False]
)
def test_all_strategies_future_independence(
    prices, strategy, allow_short
):

    modified = prices.copy()

    modified.iloc[150:] *= 1.5

    original = generate_signals(
        prices,
        strategy=strategy,
        allow_short=allow_short
    )

    changed = generate_signals(
        modified,
        strategy=strategy,
        allow_short=allow_short
    )

    np.testing.assert_allclose(
        original.iloc[:150],
        changed.iloc[:150]
    )


# ==================================================
# BACKTEST ACCOUNTING
# ==================================================

@pytest.mark.parametrize(
    "strategy", STRATEGIES
)
def test_equity_accounting(prices, strategy):

    capital = 10000

    result = run_backtest(
        prices,
        strategy=strategy,
        initial_capital=capital
    )

    history = result["history"]

    expected = capital * np.cumprod(
        1 + history["Strategy Return"].to_numpy()
    )

    np.testing.assert_allclose(
        history["Strategy Equity"],
        expected
    )


@pytest.mark.parametrize(
    "strategy", STRATEGIES
)
def test_signal_execution_lag(prices, strategy):

    result = run_backtest(
        prices,
        strategy=strategy
    )

    expected = generate_signals(
        prices,
        strategy=strategy
    ).shift(1).fillna(0)

    history = result["history"]

    np.testing.assert_allclose(
        history["Position"],
        expected.loc[history.index]
    )


@pytest.mark.parametrize(
    "strategy", STRATEGIES
)
def test_transaction_cost_accounting(
    prices, strategy
):

    result = run_backtest(
        prices,
        strategy=strategy,
        transaction_cost=0.002
    )

    history = result["history"]

    np.testing.assert_allclose(
        history["Transaction Cost"],
        history["Turnover"] * 0.002
    )

    np.testing.assert_allclose(
        history["Strategy Return"],
        history["Gross Strategy Return"]
        - history["Transaction Cost"]
    )

    assert result[
        "strategy_statistics"
    ]["Total Transaction Costs"] == pytest.approx(
        history["Transaction Cost Amount"].sum()
    )


@pytest.mark.parametrize(
    "strategy", STRATEGIES
)
def test_drawdown_nonpositive(prices, strategy):

    result = run_backtest(
        prices,
        strategy=strategy
    )

    history = result["history"]

    assert (
        history["Strategy Drawdown"] <= 0
    ).all()

    assert (
        history["Benchmark Drawdown"] <= 0
    ).all()