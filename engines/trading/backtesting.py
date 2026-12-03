
# CN Quant Lab
# Module 12 - Historical Backtesting Engine

import numpy as np
import pandas as pd

from engines.market.market_data import get_market_data


# AVAILABLE STRATEGIES

STRATEGIES = [
    "Buy & Hold",
    "Moving Average Crossover",
    "Momentum",
    "Mean Reversion",
    "Volatility Targeting"
]


# TRADING SIGNAL GENERATION

def generate_signals(
    prices,
    strategy="Moving Average Crossover",
    fast_window=20,
    slow_window=50,
    momentum_window=20,
    mean_window=20,
    entry_zscore=2.0,
    target_volatility=0.15,
    volatility_window=20,
    max_leverage=1.0,
    trading_days=252,
    allow_short=False
):

    prices = pd.Series(
        prices,
        dtype=float
    ).copy()

    if prices.empty or (prices <= 0).any():

        raise ValueError(
            "Prices must be positive and non-empty."
        )

    if strategy not in STRATEGIES:

        raise ValueError("Unknown strategy.")

    if min(
        fast_window,
        slow_window,
        momentum_window,
        mean_window,
        volatility_window
    ) < 2:

        raise ValueError(
            "Rolling windows must be at least 2."
        )

    if fast_window >= slow_window:

        raise ValueError(
            "Fast window must be below slow window."
        )

    if max_leverage <= 0 or target_volatility <= 0:

        raise ValueError(
            "Leverage and volatility target must be positive."
        )

    if entry_zscore <= 0:

        raise ValueError(
            "Entry z-score must be positive."
        )

    signals = pd.Series(
        0.0,
        index=prices.index
    )

    returns = prices.pct_change()

    # STRATEGY 1 - BUY & HOLD

    if strategy == "Buy & Hold":

        signals[:] = 1.0

    # STRATEGY 2 - MOVING AVERAGE CROSSOVER

    elif strategy == "Moving Average Crossover":

        fast_ma = prices.rolling(
            fast_window
        ).mean()

        slow_ma = prices.rolling(
            slow_window
        ).mean()

        valid = slow_ma.notna()

        signals.loc[valid] = np.where(
            fast_ma.loc[valid] > slow_ma.loc[valid],
            1.0,
            -1.0 if allow_short else 0.0
        )

    # STRATEGY 3 - MOMENTUM

    elif strategy == "Momentum":

        momentum = prices.pct_change(
            momentum_window
        )

        valid = momentum.notna()

        signals.loc[valid] = np.where(
            momentum.loc[valid] > 0,
            1.0,
            -1.0 if allow_short else 0.0
        )

    # STRATEGY 4 - MEAN REVERSION

    elif strategy == "Mean Reversion":

        rolling_mean = prices.rolling(
            mean_window
        ).mean()

        rolling_std = prices.rolling(
            mean_window
        ).std()

        zscore = (
            prices - rolling_mean
        ) / rolling_std.replace(0, np.nan)

        position = 0.0

        for i in range(len(prices)):

            z = zscore.iloc[i]

            if not np.isfinite(z):

                position = 0.0

            elif position == 0:

                if z <= -entry_zscore:

                    position = 1.0

                elif (
                    allow_short
                    and z >= entry_zscore
                ):

                    position = -1.0

            elif position > 0 and z >= 0:

                position = 0.0

            elif position < 0 and z <= 0:

                position = 0.0

            signals.iloc[i] = position

    # STRATEGY 5 - VOLATILITY TARGETING

    else:  # Volatility Targeting":

        realized_vol = (
            returns
            .rolling(volatility_window)
            .std()
            * np.sqrt(trading_days)
        )

        signals = (
            target_volatility
            / realized_vol.replace(0, np.nan)
        )

        signals = signals.replace(
            [np.inf, -np.inf],
            np.nan
        ).fillna(0)

        signals = signals.clip(
            lower=0,
            upper=max_leverage
        )

    return signals.clip(
        lower=-max_leverage if allow_short else 0,
        upper=max_leverage
    )


# PERFORMANCE STATISTICS

def performance_statistics(
    returns,
    initial_capital=10000,
    risk_free_rate=0.0,
    trading_days=252
):

    returns = pd.Series(
        returns,
        dtype=float
    ).dropna()

    if len(returns) < 2:

        raise ValueError(
            "Insufficient return observations."
        )

    if not np.isfinite(returns).all():

        raise ValueError(
            "Non-finite returns detected."
        )

    if (returns <= -1).any():

        raise ValueError(
            "Portfolio insolvency detected."
        )

    equity = initial_capital * (
        1 + returns
    ).cumprod()

    total_return = (
        equity.iloc[-1]
        / initial_capital
        - 1
    )

    years = len(returns) / trading_days

    cagr = (
        (1 + total_return) ** (1 / years)
        - 1
    )

    annual_volatility = (
        returns.std()
        * np.sqrt(trading_days)
    )

    daily_rf = (
        (1 + risk_free_rate)
        ** (1 / trading_days)
        - 1
    )

    excess_returns = returns - daily_rf

    sharpe = (
        excess_returns.mean()
        / returns.std()
        * np.sqrt(trading_days)
        if returns.std() > 1e-12
        else np.nan
    )

    downside = np.minimum(
        excess_returns.to_numpy(),
        0
    )

    downside_deviation = (
        np.sqrt(np.mean(downside ** 2))
        * np.sqrt(trading_days)
    )

    sortino = (
        excess_returns.mean()
        * trading_days
        / downside_deviation
        if downside_deviation > 0
        else np.nan
    )

    running_peak = equity.cummax().clip(
        lower=initial_capital
    )

    drawdown = equity / running_peak - 1

    max_drawdown = float(drawdown.min())

    calmar = (
        cagr / abs(max_drawdown)
        if max_drawdown < 0
        else np.nan
    )

    return {

        "Initial Capital":
            float(initial_capital),

        "Final Capital":
            float(equity.iloc[-1]),

        "Total Return":
            float(total_return),

        "CAGR":
            float(cagr),

        "Annualized Volatility":
            float(annual_volatility),

        "Sharpe Ratio":
            float(sharpe),

        "Sortino Ratio":
            float(sortino),

        "Calmar Ratio":
            float(calmar),

        "Maximum Drawdown":
            max_drawdown,

        "Positive Days":
            float((returns > 0).mean()),

        "Best Day":
            float(returns.max()),

        "Worst Day":
            float(returns.min()),

        "Observations":
            len(returns)
    }


# HISTORICAL BACKTEST

def run_backtest(
    prices,
    strategy="Moving Average Crossover",
    initial_capital=10000,
    transaction_cost=0.001,
    risk_free_rate=0.0,
    trading_days=252,
    **strategy_parameters
):

    prices = pd.Series(
        prices,
        dtype=float
    ).dropna().sort_index()

    if len(prices) < 3:

        raise ValueError(
            "Insufficient historical prices."
        )

    if prices.index.has_duplicates:

        raise ValueError(
            "Duplicate timestamps detected."
        )

    if not np.isfinite(prices).all():

        raise ValueError(
            "Invalid historical prices."
        )

    if initial_capital <= 0:

        raise ValueError(
            "Initial capital must be positive."
        )

    if not 0 <= transaction_cost < 1:

        raise ValueError(
            "Invalid transaction cost."
        )

    if risk_free_rate <= -1:

        raise ValueError(
            "Invalid risk-free rate."
        )

    df = pd.DataFrame({
        "Price": prices
    })

    df["Market Return"] = (
        prices.pct_change()
    )

    df["Signal"] = generate_signals(
        prices,
        strategy=strategy,
        trading_days=trading_days,
        **strategy_parameters
    )

    # PREVENT LOOK-AHEAD BIAS
    # Signal at t-1 determines exposure at t

    df["Position"] = (
        df["Signal"]
        .shift(1)
        .fillna(0)
    )

    df["Turnover"] = (
        df["Position"]
        .diff()
        .abs()
        .fillna(df["Position"].abs())
    )

    df["Transaction Cost"] = (
        df["Turnover"]
        * transaction_cost
    )

    daily_rf = (
        (1 + risk_free_rate)
        ** (1 / trading_days)
        - 1
    )

    df["Gross Strategy Return"] = (
        df["Position"]
        * df["Market Return"]
        + (1 - df["Position"]) * daily_rf
    )

    df["Strategy Return"] = (
        df["Gross Strategy Return"]
        - df["Transaction Cost"]
    )

    # BENCHMARK - BUY & HOLD

    df["Benchmark Return"] = (
        df["Market Return"]
    )

    df = df.dropna(
        subset=["Market Return"]
    ).copy()

    df.iloc[
        0,
        df.columns.get_loc("Benchmark Return")
    ] -= transaction_cost

    if (
        (df["Strategy Return"] <= -1).any()
        or (df["Benchmark Return"] <= -1).any()
    ):

        raise ValueError(
            "Portfolio insolvency detected."
        )

    # EQUITY CURVES

    df["Strategy Equity"] = (
        initial_capital
        * (1 + df["Strategy Return"]).cumprod()
    )

    df["Benchmark Equity"] = (
        initial_capital
        * (1 + df["Benchmark Return"]).cumprod()
    )

    # TRANSACTION COSTS IN CURRENCY

    previous_equity = (
        df["Strategy Equity"]
        .shift(1)
        .fillna(initial_capital)
    )

    df["Transaction Cost Amount"] = (
        previous_equity
        * df["Transaction Cost"]
    )

    df["Cumulative Costs"] = (
        df["Transaction Cost Amount"].cumsum()
    )

    # DRAWDOWNS

    df["Strategy Drawdown"] = (
        df["Strategy Equity"]
        / df["Strategy Equity"]
        .cummax()
        .clip(lower=initial_capital)
        - 1
    )

    df["Benchmark Drawdown"] = (
        df["Benchmark Equity"]
        / df["Benchmark Equity"]
        .cummax()
        .clip(lower=initial_capital)
        - 1
    )

    # ROLLING SHARPE RATIO

    rolling_returns = (
        df["Strategy Return"] - daily_rf
    )

    df["Rolling Sharpe 60D"] = (
        rolling_returns.rolling(60).mean()
        / df["Strategy Return"]
        .rolling(60)
        .std()
        .replace(0, np.nan)
        * np.sqrt(trading_days)
    )

    # PERFORMANCE COMPARISON

    strategy_stats = performance_statistics(
        df["Strategy Return"],
        initial_capital=initial_capital,
        risk_free_rate=risk_free_rate,
        trading_days=trading_days
    )

    benchmark_stats = performance_statistics(
        df["Benchmark Return"],
        initial_capital=initial_capital,
        risk_free_rate=risk_free_rate,
        trading_days=trading_days
    )

    strategy_stats["Total Transaction Costs"] = (
        float(df["Cumulative Costs"].iloc[-1])
    )

    strategy_stats["Total Turnover"] = (
        float(df["Turnover"].sum())
    )

    strategy_stats["Rebalancing Events"] = (
        int((df["Turnover"] > 1e-10).sum())
    )

    strategy_stats["Average Gross Exposure"] = (
        float(df["Position"].abs().mean())
    )

    comparison = pd.DataFrame({

        "Strategy": strategy_stats,

        "Benchmark": benchmark_stats
    })

    return {

        "history": df,

        "strategy_statistics": strategy_stats,

        "benchmark_statistics": benchmark_stats,

        "comparison": comparison
    }


# MULTI-STRATEGY COMPARISON

def compare_strategies(
    prices,
    initial_capital=10000,
    transaction_cost=0.001,
    risk_free_rate=0.0,
    trading_days=252,
    **strategy_parameters
):

    results = {}

    equity_curves = {}

    for strategy in STRATEGIES:

        result = run_backtest(
            prices,
            strategy=strategy,
            initial_capital=initial_capital,
            transaction_cost=transaction_cost,
            risk_free_rate=risk_free_rate,
            trading_days=trading_days,
            **strategy_parameters
        )

        results[strategy] = result[
            "strategy_statistics"
        ]

        equity_curves[strategy] = result[
            "history"
        ]["Strategy Equity"]

    return (
        pd.DataFrame(results).T,
        pd.DataFrame(equity_curves)
    )


# MODEL VALIDATION

if __name__ == "__main__":

    print("\n===== CN QUANT LAB =====")
    print("HISTORICAL BACKTESTING ENGINE")

    # DETERMINISTIC TEST DATA

    rng = np.random.default_rng(42)

    synthetic_returns = rng.normal(
        0.0003,
        0.012,
        750
    )

    synthetic_prices = pd.Series(
        100 * np.cumprod(
            1 + synthetic_returns
        ),
        index=pd.bdate_range(
            "2023-01-02",
            periods=750
        )
    )

    # TEST 1 - BUY & HOLD

    buy_hold = run_backtest(
        synthetic_prices,
        strategy="Buy & Hold",
        transaction_cost=0
    )

    assert np.allclose(
        buy_hold["history"]["Strategy Equity"],
        buy_hold["history"]["Benchmark Equity"]
    )

    print("Buy & Hold benchmark test: PASSED")

    # TEST 2 - NO LOOK-AHEAD BIAS

    result = run_backtest(
        synthetic_prices,
        strategy="Moving Average Crossover"
    )

    history = result["history"]

    expected_positions = generate_signals(
        synthetic_prices
    ).shift(1).fillna(0)

    assert np.allclose(
        history["Position"],
        expected_positions.loc[history.index]
    )

    print("Signal lag test: PASSED")

    # TEST 3 - TRANSACTION COSTS

    no_cost = run_backtest(
        synthetic_prices,
        transaction_cost=0
    )

    with_cost = run_backtest(
        synthetic_prices,
        transaction_cost=0.001
    )

    assert (
        with_cost["strategy_statistics"]["Final Capital"]
        <= no_cost["strategy_statistics"]["Final Capital"]
    )

    print("Transaction cost test: PASSED")

    # TEST 4 - DRAWDOWN

    assert (
        history["Strategy Drawdown"] <= 0
    ).all()

    print("Drawdown test: PASSED")

    # TEST 5 - FUTURE DATA INDEPENDENCE

    original_signals = generate_signals(
        synthetic_prices
    )

    modified_prices = synthetic_prices.copy()

    modified_prices.iloc[500:] *= 2

    modified_signals = generate_signals(
        modified_prices
    )

    assert np.allclose(
        original_signals.iloc[:500],
        modified_signals.iloc[:500]
    )

    print("Future data independence test: PASSED")

    # TEST 6 - ALL STRATEGIES

    stats, curves = compare_strategies(
        synthetic_prices
    )

    assert len(stats) == len(STRATEGIES)

    assert np.isfinite(
        curves.to_numpy()
    ).all()

    print("Multi-strategy test: PASSED")

    print("\nBacktesting validation tests: PASSED")

    # REAL MARKET BACKTEST

    try:

        market = get_market_data(
            "AAPL",
            period="5y"
        )

        stats, curves = compare_strategies(
            market["Close"],
            initial_capital=10000,
            transaction_cost=0.001,
            risk_free_rate=0.03
        )

        print("\n===== REAL MARKET BACKTEST =====")

        print(
            stats[
                [
                    "Final Capital",
                    "Total Return",
                    "CAGR",
                    "Sharpe Ratio",
                    "Maximum Drawdown"
                ]
            ].round(4).to_string()
        )

        print("\nReal market backtest: COMPLETED")

    except Exception as error:

        print(
            "\nReal market backtest unavailable:",
            error
        )
