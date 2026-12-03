
# 11 — Historical Backtesting and Systematic Trading

## 1. Overview

The Historical Backtesting engine provides a quantitative framework for evaluating systematic trading strategies using historical financial market observations.

Source: `engines/trading/backtesting.py`

The engine implements:

- Five systematic trading strategies.
- Historical signal generation.
- Lagged position construction.
- Long-only and optional short-selling exposure.
- Volatility-based position sizing.
- Transaction cost modelling.
- Cash remuneration and simplified financing.
- Strategy and benchmark equity curves.
- Risk-adjusted performance statistics.
- Drawdown analysis.
- Rolling Sharpe ratio.
- Multi-strategy comparison.
- Deterministic validation tests.

The engine uses NumPy and pandas and integrates with the Real Market Data engine.

Its objective is to provide a transparent and reproducible research environment rather than an institutional execution simulator.

---

## 2. What Is Backtesting?

Backtesting consists of evaluating a predefined trading methodology using historical market observations.

A trading strategy transforms information available at time t into a desired portfolio exposure.

Mathematically:

$$
s_t=f(\mathcal{F}_t;\theta)
$$

Where:

- $s_t$ is the trading signal.
- $\mathcal{F}_t$ is the information available at time t.
- $\theta$ represents the strategy parameters.
- $f$ is the decision rule.

A valid historical simulation must respect the chronological availability of information.

The backtesting process attempts to answer the following questions:

- How would a strategy have performed historically?
- What risks would it have generated?
- How sensitive is its performance to transaction costs?
- How frequently would positions have changed?
- How does its performance compare with a passive benchmark?
- Does the strategy provide attractive risk-adjusted historical returns?

Historical performance does not guarantee future profitability.

---

## 3. Backtesting Architecture

The engine follows a sequential analytical pipeline:

1. Historical price acquisition.
2. Price validation and chronological sorting.
3. Market return calculation.
4. Trading signal generation.
5. Signal lagging.
6. Portfolio exposure calculation.
7. Turnover calculation.
8. Transaction cost estimation.
9. Gross strategy return calculation.
10. Net strategy return calculation.
11. Equity curve construction.
12. Benchmark comparison.
13. Performance and risk evaluation.

The separation between signal generation and portfolio accounting improves methodological transparency.

---

## 4. Mathematical Framework

Let:

$$
P_t
$$

represent the asset price at observation t.

The market simple return is:

$$
R_t^M=\frac{P_t}{P_{t-1}}-1
$$

The strategy signal is:

$$
s_t
$$

The implemented portfolio exposure is:

$$
\boxed{w_t=s_{t-1}}
$$

The exposure determines the proportion of portfolio capital allocated to the risky asset.

Examples:

| Exposure | Interpretation |
|---:|---|
| -1.0 | 100% short exposure |
| -0.5 | 50% short exposure |
| 0.0 | Fully allocated to cash |
| 0.5 | 50% long exposure |
| 1.0 | 100% long exposure |
| 1.5 | 150% leveraged long exposure |

These exposures represent portfolio weights rather than fixed numbers of shares.

---

## 5. Available Trading Strategies

The engine implements five systematic methodologies.

| Strategy | Main principle |
|---|---|
| Buy & Hold | Passive market exposure |
| Moving Average Crossover | Trend following |
| Momentum | Return persistence |
| Mean Reversion | Return toward a historical reference level |
| Volatility Targeting | Risk-based exposure adjustment |

The strategies represent different approaches to market participation.

Their relative historical performance depends on market conditions, parameters, financing assumptions and transaction costs.

---

## 6. Strategy 1 — Buy & Hold

Buy & Hold maintains continuous long exposure to the underlying asset.

The desired signal is:

$$
s_t=1
$$

Subject to the configured exposure limit.

The implementation is:

```python
if strategy == "Buy & Hold":
    signals[:] = 1.0
```

With a maximum leverage of at least one, the portfolio remains fully invested after the initial signal lag.

Ignoring transaction costs:

$$
R_t^P=R_t^M
$$

Portfolio wealth evolves according to:

$$
V_t=V_{t-1}(1+R_t^M)
$$

Therefore:

$$
V_T=V_0\frac{P_T}{P_0}
$$

This strategy provides a reference against which active systematic strategies can be evaluated.

### Advantages

- Low turnover.
- Simple implementation.
- Continuous market participation.
- Limited dependence on trading parameters.

### Limitations

- Full exposure to market declines.
- No explicit volatility management.
- No tactical downside protection.

---

## 7. Strategy 2 — Moving Average Crossover

A moving average smooths historical price observations.

For a window of n observations:

$$
SMA_n(t)=\frac{1}{n}\sum_{j=0}^{n-1}P_{t-j}
$$

The engine uses two moving averages:

$$
SMA_{\text{fast}}
$$

and:

$$
SMA_{\text{slow}}
$$

The default windows are:

- Fast window: 20 observations.
- Slow window: 50 observations.

The fast window must be strictly smaller than the slow window.

---

## 8. Moving Average Trading Rule

For a long-only strategy:

$$
s_t=
\begin{cases}
1 & SMA_{\text{fast}}(t)>SMA_{\text{slow}}(t)\\
0 & SMA_{\text{fast}}(t)\leq SMA_{\text{slow}}(t)
\end{cases}
$$

When short selling is enabled:

$$
s_t=
\begin{cases}
1 & SMA_{\text{fast}}(t)>SMA_{\text{slow}}(t)\\
-1 & SMA_{\text{fast}}(t)\leq SMA_{\text{slow}}(t)
\end{cases}
$$

Signals remain zero during the initial warm-up period.

The implementation uses:

```python
fast_ma = prices.rolling(fast_window).mean()
slow_ma = prices.rolling(slow_window).mean()

valid = slow_ma.notna()

signals.loc[valid] = np.where(
    fast_ma.loc[valid] > slow_ma.loc[valid],
    1.0,
    -1.0 if allow_short else 0.0
)
```

The engine generates a persistent target exposure based on the relative moving average levels.

It does not generate an isolated order only on the crossover date.

---

## 9. Economic Interpretation of Trend Following

Trend-following strategies attempt to participate in persistent directional market movements.

A positive trend may arise from:

- Gradual information diffusion.
- Investor behavioural biases.
- Persistent institutional flows.
- Macroeconomic developments.
- Changes in market expectations.

Moving average strategies can perform differently across market regimes.

| Market regime | Potential behaviour |
|---|---|
| Persistent upward trend | Participation in appreciation |
| Persistent downward trend | Reduced exposure or short positioning |
| Sideways market | Repeated false signals |
| Sudden reversal | Delayed adjustment |

Repeated false signals are commonly described as whipsaw effects.

Moving averages are lagging indicators and cannot anticipate market reversals with certainty.

---

## 10. Strategy 3 — Momentum

Momentum strategies investigate whether recent price movements persist.

The engine calculates the simple return over a configurable historical window:

$$
M_t=\frac{P_t}{P_{t-n}}-1
$$

The default momentum window is 20 observations.

The implementation is:

```python
momentum = prices.pct_change(momentum_window)
```

For a long-only strategy:

$$
s_t=
\begin{cases}
1 & M_t>0\\
0 & M_t\leq0
\end{cases}
$$

When short selling is enabled:

$$
s_t=
\begin{cases}
1 & M_t>0\\
-1 & M_t\leq0
\end{cases}
$$

Signals remain zero when the momentum observation is unavailable.

---

## 11. Momentum Example

Consider:

$$
P_{t-20}=100
$$

and:

$$
P_t=112
$$

The momentum indicator is:

$$
M_t=\frac{112}{100}-1=12\%
$$

The desired signal is positive.

Under the engine's execution convention:

$$
s_t=1
$$

and:

$$
w_{t+1}=1
$$

The strategy therefore applies the long exposure to the subsequent observation-period return.

The engine implements time-series momentum on an individual asset.

It does not implement cross-sectional momentum ranking across a universe of securities.

---

## 12. Strategy 4 — Mean Reversion

Mean reversion strategies investigate whether deviations from a historical reference level are followed by movements back toward that level.

The engine calculates a rolling price mean:

$$
\mu_t=\frac{1}{n}\sum_{j=0}^{n-1}P_{t-j}
$$

The rolling sample standard deviation is:

$$
\sigma_t=
\sqrt{
\frac{1}{n-1}
\sum_{j=0}^{n-1}(P_{t-j}-\mu_t)^2
}
$$

The standardized price deviation is:

$$
\boxed{
Z_t=\frac{P_t-\mu_t}{\sigma_t}
}
$$

The default rolling window is 20 observations.

The default entry threshold is two standard deviations.

---

## 13. Z-Score Interpretation

The z-score measures the distance between the current price and its rolling historical mean in units of rolling standard deviation.

| Z-score | Interpretation |
|---:|---|
| -3 | Three standard deviations below the mean |
| -2 | Two standard deviations below the mean |
| -1 | One standard deviation below the mean |
| 0 | At the rolling mean |
| +1 | One standard deviation above the mean |
| +2 | Two standard deviations above the mean |
| +3 | Three standard deviations above the mean |

A negative z-score does not establish that an asset is fundamentally undervalued.

A positive z-score does not establish that an asset is fundamentally overvalued.

The indicator measures statistical deviation from a moving reference level.

---

## 14. Mean Reversion Entry and Exit Rules

Let a denote the positive entry threshold.

The default is:

$$
a=2
$$

### Long entry

When the strategy is flat:

$$
Z_t\leq-a
$$

generates a long signal.

### Short entry

When the strategy is flat and short selling is enabled:

$$
Z_t\geq a
$$

generates a short signal.

### Long exit

An existing long signal returns to zero when:

$$
Z_t\geq0
$$

### Short exit

An existing short signal returns to zero when:

$$
Z_t\leq0
$$

Otherwise, the existing signal is retained.

Non-finite z-scores reset the signal to zero.

The strategy does not immediately reverse an existing position on the same observation when its exit condition is triggered.

---

## 15. Stateful Signal Generation

Unlike the moving average and momentum strategies, the mean reversion strategy maintains an internal position state.

```python
position = 0.0

for i in range(len(prices)):

    z = zscore.iloc[i]

    if not np.isfinite(z):
        position = 0.0

    elif position == 0:

        if z <= -entry_zscore:
            position = 1.0

        elif allow_short and z >= entry_zscore:
            position = -1.0

    elif position > 0 and z >= 0:
        position = 0.0

    elif position < 0 and z <= 0:
        position = 0.0

    signals.iloc[i] = position
```

The resulting signal depends on both the current z-score and the previous signal state.

This introduces path dependence into the trading rule.

The separation between entry and exit thresholds creates a form of hysteresis that can reduce repeated position changes near the entry threshold.

---

## 16. Mean Reversion Example

Assume a long-only strategy with an entry threshold of two.

| Observation | Z-score | Desired signal | Decision |
|---|---:|---:|---|
| 1 | -0.5 | 0 | Remain flat |
| 2 | -1.5 | 0 | Remain flat |
| 3 | -2.2 | 1 | Long entry |
| 4 | -2.8 | 1 | Maintain long |
| 5 | -1.1 | 1 | Maintain long |
| 6 | -0.2 | 1 | Maintain long |
| 7 | +0.1 | 0 | Exit |

The actual portfolio exposure follows the desired signal with a one-observation lag.

The rolling mean and standard deviation continue to evolve throughout the holding period.

---

## 17. Mean Reversion and the Ornstein-Uhlenbeck Process

A classical continuous-time mean-reverting process is the Ornstein-Uhlenbeck process:

$$
dX_t=\kappa(\theta-X_t)dt+\sigma dW_t
$$

Where:

- $\kappa$ is the speed of mean reversion.
- $\theta$ is the long-term mean.
- $\sigma$ is the diffusion volatility.
- $W_t$ is a Brownian motion.

The conditional expectation is:

$$
\mathbb{E}[X_t|X_0]
=
\theta+(X_0-\theta)e^{-\kappa t}
$$

The mean reversion half-life is:

$$
\boxed{
t_{1/2}=\frac{\ln 2}{\kappa}
}
$$

The current engine does not estimate an Ornstein-Uhlenbeck process.

Its rolling z-score strategy is a heuristic statistical trading rule.

The Ornstein-Uhlenbeck model provides theoretical context for future research into stationary spreads and statistical arbitrage.

---

## 18. Mean Reversion Limitations

The current strategy does not test whether the underlying price series is stationary.

It does not estimate:

- Mean reversion speed.
- Statistical half-life.
- Cointegration relationships.
- Structural breaks.
- Fundamental equilibrium values.

A trending asset may continue moving away from its historical mean.

Consequently, a mean reversion position can remain exposed to substantial adverse price movements.

The current implementation does not include stop-loss rules or maximum holding periods.

---

## 19. Strategy 5 — Volatility Targeting

Volatility targeting adjusts risky asset exposure according to estimated market volatility.

The objective is to maintain a more stable level of portfolio risk.

Let:

$$
\sigma^*
$$

represent the target annualized volatility.

Let:

$$
\widehat{\sigma}_t
$$

represent estimated annualized market volatility.

The unconstrained desired exposure is:

$$
\boxed{
s_t=\frac{\sigma^*}{\widehat{\sigma}_t}
}
$$

The default target volatility is:

$$
\sigma^*=15\%
$$

The default volatility estimation window is 20 observations.

---

## 20. Volatility Targeting Derivation

For a portfolio containing one risky asset and a deterministic cash allocation:

$$
R_t^P=wR_t^M+(1-w)R_t^f
$$

Assuming the cash return is deterministic:

$$
\operatorname{Var}(R_t^P)
=
w^2\operatorname{Var}(R_t^M)
$$

Therefore:

$$
\sigma_P=|w|\sigma_M
$$

For a long-only exposure and a target portfolio volatility:

$$
\sigma^*=w\widehat{\sigma}_M
$$

Solving for w gives:

$$
\boxed{
w=\frac{\sigma^*}{\widehat{\sigma}_M}
}
$$

This relationship is exact under the simplified constant-exposure and deterministic-cash assumptions.

In practice, future realized volatility is unknown.

Consequently, the strategy targets estimated risk rather than guaranteeing a realized volatility level.

---

## 21. Volatility Targeting Implementation

The engine estimates volatility from the rolling sample standard deviation of simple market returns.

```python
realized_vol = (
    returns
    .rolling(volatility_window)
    .std()
    * np.sqrt(trading_days)
)
```

Desired exposure is calculated as:

```python
signals = (
    target_volatility
    / realized_vol.replace(0, np.nan)
)
```

Missing and infinite values are converted to zero exposure.

```python
signals = signals.replace(
    [np.inf, -np.inf],
    np.nan
).fillna(0)
```

The signal is then constrained:

```python
signals = signals.clip(
    lower=0,
    upper=max_leverage
)
```

Therefore:

$$
s_t=
\min\left(
L_{\max},
\frac{\sigma^*}{\widehat{\sigma}_t}
\right)
$$

when the volatility estimate is valid and positive.

Volatility targeting remains long-only even when the general allow_short parameter is enabled.

---

## 22. Volatility Targeting Numerical Example

Assume:

$$
\sigma^*=15\%
$$

and a maximum leverage of 1.5.

| Estimated volatility | Unconstrained exposure | Implemented exposure |
|---:|---:|---:|
| 5% | 300% | 150% |
| 10% | 150% | 150% |
| 15% | 100% | 100% |
| 20% | 75% | 75% |
| 30% | 50% | 50% |
| 50% | 30% | 30% |
| 60% | 25% | 25% |

The strategy reduces exposure when estimated market volatility increases.

When estimated volatility decreases, exposure may increase up to the configured leverage limit.

The default maximum leverage of one prevents exposure above 100%.

---

## 23. Volatility Targeting Limitations

Historical volatility is an imperfect estimate of future volatility.

Potential limitations include:

- Delayed response to market shocks.
- Estimation uncertainty.
- Volatility clustering.
- Increased turnover during changing market conditions.
- Procyclical exposure reduction.
- Financing costs when leveraged.
- Exposure concentration in low-volatility regimes.

A sudden market crash may occur before the strategy has reduced exposure.

The strategy is not a guaranteed downside protection mechanism.

---

## 24. Signal Generation Interface

The core signal generation function is:

```python
generate_signals(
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
)
```

The function returns a pandas Series containing desired portfolio exposures.

All signals are constrained by:

```python
return signals.clip(
    lower=-max_leverage if allow_short else 0,
    upper=max_leverage
)
```

For the directional strategies, the unscaled signals are generally -1, 0 or +1.

Increasing maximum leverage above one does not automatically increase these directional signals.

Volatility targeting can produce fractional or leveraged exposures.

---

## 25. Signal Validation

The signal generation function checks:

- The price series is non-empty.
- Prices are strictly positive.
- The selected strategy is supported.
- All rolling windows are at least two observations.
- The fast window is smaller than the slow window.
- Maximum leverage is positive.
- Target volatility is positive.
- Entry z-score is positive.

The window and parameter checks apply even when some parameters are irrelevant to the selected strategy.

The main backtesting function additionally removes missing prices and rejects non-finite prices and duplicate timestamps.

The standalone signal function does not independently reject every possible non-finite input.

---

## 26. Look-Ahead Bias

Look-ahead bias occurs when a historical simulation uses information that would not have been available at the time of a trading decision.

Suppose a signal is calculated using the closing price at time t.

An invalid simulation might calculate:

$$
R_t^P=s_tR_t^M
$$

This applies a signal based on the closing price at time t to a return that has already occurred.

The strategy may therefore appear artificially profitable.

A valid chronological convention requires that the signal determines subsequent exposure.

The current engine uses:

$$
\boxed{
w_t=s_{t-1}
}
$$

---

## 27. Signal Lag Implementation

The engine explicitly shifts trading signals by one observation:

```python
df["Position"] = (
    df["Signal"]
    .shift(1)
    .fillna(0)
)
```

This separates signal generation from subsequent return application.

The timing convention is:

| Time | Available information | Action |
|---|---|---|
| t-1 | Historical prices through t-1 | Generate signal |
| t | Return from t-1 to t | Apply previous signal |
| t | Updated closing price | Generate next signal |

The initial position is zero before the first signal becomes available.

The first row has no market return and is subsequently removed from the performance history.

---

## 28. Execution Timing Assumptions

The one-observation signal lag prevents the direct use of contemporaneous returns in signal-based return calculations.

However, it does not eliminate every possible source of look-ahead bias.

The model effectively assumes that the signal calculated using a closing observation can determine exposure for the following close-to-close return.

Actual execution may occur at a different price because of:

- Overnight gaps.
- Market opening auctions.
- Order submission delays.
- Bid-ask spreads.
- Available liquidity.
- Slippage.

A more detailed execution model would distinguish signal timestamps, order timestamps and execution timestamps.

The current engine should therefore be interpreted as a simplified historical portfolio-weight simulation.

---

## 29. Cash Allocation and Financing

Let the annual effective risk-free rate be:

$$
r_f
$$

For D observations per year, the equivalent observation-period rate is:

$$
\boxed{
r_{f,d}=(1+r_f)^{1/D}-1
}
$$

The engine uses:

```python
daily_rf = (
    (1 + risk_free_rate)
    ** (1 / trading_days)
    - 1
)
```

The default annualization convention is:

$$
D=252
$$

If the risky asset exposure is w, the residual cash allocation is:

$$
1-w
$$

Examples:

| Risky exposure | Cash allocation |
|---:|---:|
| 0.0 | 100% |
| 0.5 | 50% |
| 1.0 | 0% |
| 1.5 | -50% |
| -1.0 | 200% |

Negative cash represents simplified borrowing.

Short exposure generates an increased theoretical cash balance.

The engine applies the same risk-free rate to lending and borrowing.

It does not separately model short borrow fees, collateral restrictions or margin requirements.

---

## 30. Gross Strategy Return

The gross portfolio return is:

$$
\boxed{
R_t^{P,\text{gross}}
=
w_tR_t^M+(1-w_t)r_{f,d}
}
$$

The implementation is:

```python
df["Gross Strategy Return"] = (
    df["Position"]
    * df["Market Return"]
    + (1 - df["Position"]) * daily_rf
)
```

For a fully invested long portfolio:

$$
w_t=1
$$

Therefore:

$$
R_t^{P,\text{gross}}=R_t^M
$$

For a portfolio allocated entirely to cash:

$$
w_t=0
$$

Therefore:

$$
R_t^{P,\text{gross}}=r_{f,d}
$$

For a leveraged long position:

$$
w_t>1
$$

The cash component becomes negative and introduces simplified financing costs.

---

## 31. Turnover

The engine measures turnover as the absolute change in target portfolio exposure:

$$
\boxed{
\tau_t=|w_t-w_{t-1}|
}
$$

The implementation is:

```python
df["Turnover"] = (
    df["Position"]
    .diff()
    .abs()
    .fillna(df["Position"].abs())
)
```

Examples:

| Previous exposure | New exposure | Turnover |
|---:|---:|---:|
| 0 | 1 | 1 |
| 1 | 0 | 1 |
| 1 | 0.5 | 0.5 |
| 0.5 | 0.8 | 0.3 |
| 1 | -1 | 2 |
| -1 | 0 | 1 |

A direct reversal from a fully long position to a fully short position produces turnover of two.

This represents closing the long exposure and establishing an equivalent short exposure.

The turnover measure is a target-weight approximation.

It does not account for all rebalancing trades that may be required because of market-induced weight drift.

---

## 32. Transaction Cost Model

Let c represent the proportional transaction cost rate.

The observation-period transaction cost is:

$$
\boxed{
C_t=c\tau_t
}
$$

The default transaction cost is:

$$
c=0.001
$$

This corresponds to:

$$
0.10\%=10\text{ basis points}
$$

The implementation is:

```python
df["Transaction Cost"] = (
    df["Turnover"]
    * transaction_cost
)
```

For a turnover of two:

$$
C_t=0.001\times2
$$

$$
C_t=0.002=0.20\%
$$

The transaction cost model is linear in exposure changes.

It does not separately estimate commissions, spread costs, market impact or nonlinear execution costs.

---

## 33. Net Strategy Return

The net strategy return is:

$$
\boxed{
R_t^{P,\text{net}}
=
w_tR_t^M
+
(1-w_t)r_{f,d}
-
c|w_t-w_{t-1}|
}
$$

The implementation is:

```python
df["Strategy Return"] = (
    df["Gross Strategy Return"]
    - df["Transaction Cost"]
)
```

This equation represents the central portfolio accounting relationship of the backtesting engine.

It combines:

- Market exposure.
- Cash allocation.
- Simplified financing.
- Trading costs.

---

## 34. Portfolio Accounting Example

Assume:

- Initial capital: 10,000.
- Previous exposure: 0.
- New exposure: 1.
- Market return: 2%.
- Transaction cost: 10 basis points.
- Cash return: 0%.

Turnover:

$$
\tau_t=|1-0|=1
$$

Gross strategy return:

$$
R_t^{P,\text{gross}}=1\times0.02=2\%
$$

Transaction cost:

$$
C_t=0.001\times1=0.10\%
$$

Net strategy return:

$$
R_t^{P,\text{net}}=0.02-0.001=0.019
$$

Final capital:

$$
V_t=10000(1.019)
$$

$$
\boxed{V_t=10190}
$$

The strategy generates a gross gain of 200 and incurs a modelled transaction cost of 10.

---

## 35. Equity Curve Construction

Portfolio wealth evolves through multiplicative compounding.

$$
V_t=V_{t-1}(1+R_t^P)
$$

Therefore:

$$
\boxed{
V_t=V_0\prod_{i=1}^{t}(1+R_i^P)
}
$$

The implementation is:

```python
df["Strategy Equity"] = (
    initial_capital
    * (1 + df["Strategy Return"]).cumprod()
)
```

An equity curve represents the historical evolution of simulated portfolio capital.

It incorporates both positive and negative strategy returns.

The default initial capital is 10,000 currency units.

---

## 36. Benchmark Construction

The benchmark represents a passive Buy & Hold investment in the same underlying price series.

The benchmark return is initially defined as:

```python
df["Benchmark Return"] = df["Market Return"]
```

After removing the first missing market return, the engine deducts one initial transaction cost from the first benchmark return.

The benchmark equity curve is:

```python
df["Benchmark Equity"] = (
    initial_capital
    * (1 + df["Benchmark Return"]).cumprod()
)
```

The benchmark does not incur subsequent rebalancing costs.

Neither the benchmark nor the strategy is charged a mandatory final liquidation cost.

Using the same underlying price history and initial capital facilitates consistent historical comparison.

---

## 37. Portfolio Insolvency

Multiplicative wealth accounting requires:

$$
1+R_t^P>0
$$

Therefore:

$$
R_t^P>-1
$$

The engine rejects strategy or benchmark returns at or below -100%.

Such observations represent insolvency under the simplified portfolio model.

The implementation raises:

```python
ValueError("Portfolio insolvency detected.")
```

The engine does not simulate margin calls, forced liquidation or bankruptcy recovery.

---

## 38. Transaction Costs in Currency Units

The percentage transaction cost is converted into a monetary amount using the previous strategy equity.

$$
\boxed{
C_t^{\text{currency}}
=
V_{t-1}c\tau_t
}
$$

The implementation is:

```python
previous_equity = (
    df["Strategy Equity"]
    .shift(1)
    .fillna(initial_capital)
)

df["Transaction Cost Amount"] = (
    previous_equity
    * df["Transaction Cost"]
)
```

Cumulative transaction costs are:

$$
C_{\text{cumulative}}=
\sum_{t=1}^{N}C_t^{\text{currency}}
$$

The engine records these costs separately for analytical transparency.

The difference between final capital with and without costs is not necessarily equal to cumulative monetary costs because earlier costs also affect subsequent compounding.

---

## 39. Performance Statistics

The performance statistics function is:

```python
performance_statistics(
    returns,
    initial_capital=10000,
    risk_free_rate=0.0,
    trading_days=252
)
```

It removes missing return observations and requires at least two valid observations.

It rejects non-finite returns and returns at or below -100%.

The function calculates both absolute and risk-adjusted performance metrics.

---

## 40. Total Return

Total return measures cumulative portfolio growth relative to initial capital.

$$
\boxed{
R_{\text{total}}
=
\frac{V_T}{V_0}-1
}
$$

For initial capital of 10,000 and final capital of 13,000:

$$
R_{\text{total}}
=
\frac{13000}{10000}-1
$$

$$
R_{\text{total}}=30\%
$$

Total return does not adjust for the length of the investment period.

---

## 41. Compound Annual Growth Rate

The Compound Annual Growth Rate represents the constant annual growth rate that would reproduce the observed cumulative portfolio performance.

Let:

$$
Y=\frac{N}{D}
$$

Where:

- N is the number of return observations.
- D is the annualization factor.

Then:

$$
\boxed{
CAGR=
\left(
\frac{V_T}{V_0}
\right)^{1/Y}-1
}
$$

Equivalently:

$$
CAGR=(1+R_{\text{total}})^{D/N}-1
$$

The implementation is:

```python
years = len(returns) / trading_days

cagr = (
    (1 + total_return) ** (1 / years)
    - 1
)
```

For a portfolio growing from 10,000 to 15,000 over five years:

$$
CAGR=1.5^{1/5}-1
$$

$$
CAGR\approx8.45\%
$$

CAGR is a geometric performance measure.

It differs from annualized arithmetic mean return.

---

## 42. Annualized Volatility

The sample standard deviation of strategy returns is:

$$
s_R=
\sqrt{
\frac{1}{N-1}
\sum_{t=1}^{N}(R_t-\bar{R})^2
}
$$

Annualized volatility is:

$$
\boxed{
\sigma_{\text{annual}}=s_R\sqrt{D}
}
$$

The engine uses:

```python
annual_volatility = (
    returns.std()
    * np.sqrt(trading_days)
)
```

This conventional annualization assumes a consistent observation frequency and relies on simplifying assumptions about return dependence.

Serial correlation and time-varying volatility may reduce its accuracy.

---

## 43. Sharpe Ratio

The Sharpe ratio measures excess return per unit of total return volatility.

Define the observation-period excess return:

$$
X_t=R_t-r_{f,d}
$$

The engine calculates:

$$
\boxed{
SR=
\frac{\bar{X}}{s_R}\sqrt{D}
}
$$

The implementation is:

```python
excess_returns = returns - daily_rf

sharpe = (
    excess_returns.mean()
    / returns.std()
    * np.sqrt(trading_days)
    if returns.std() > 1e-12
    else np.nan
)
```

Because the risk-free rate is constant, subtracting it does not change the standard deviation of returns.

The Sharpe ratio uses arithmetic mean excess return rather than CAGR.

---

## 44. Numerical Stability of the Sharpe Ratio

Floating-point calculations can produce extremely small positive standard deviations even when a return series is theoretically constant.

Dividing by such values may produce unrealistically large Sharpe ratios.

The engine therefore requires:

$$
s_R>10^{-12}
$$

If the standard deviation does not exceed this tolerance, the Sharpe ratio is returned as NaN.

This improves numerical stability.

The same tolerance is not currently applied to every rolling Sharpe or downside-deviation calculation.

---

## 45. Sortino Ratio

The Sortino ratio measures excess return relative to downside deviation.

Unlike total volatility, downside deviation only penalizes returns below a specified reference return.

The engine uses the observation-period risk-free return as its reference.

Define:

$$
X_t=R_t-r_{f,d}
$$

The downside component is:

$$
D_t=\min(X_t,0)
$$

Annualized downside deviation is:

$$
\boxed{
\sigma_{\text{down}}
=
\sqrt{
\frac{1}{N}
\sum_{t=1}^{N}D_t^2
}
\sqrt{D}
}
$$

The denominator includes all observations, with non-negative excess returns contributing zero.

The Sortino ratio is:

$$
\boxed{
Sortino=
\frac{D\bar{X}}{\sigma_{\text{down}}}
}
$$

The engine returns NaN when downside deviation is zero.

---

## 46. Sortino Implementation

```python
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
```

This implementation distinguishes total volatility from downside variability.

A strategy with large positive return fluctuations may have a relatively high total volatility but a lower downside deviation.

However, the Sortino ratio remains sensitive to historical sample size and the selected reference return.

---

## 47. Drawdown

The portfolio running peak includes the initial capital.

$$
M_t=
\max(V_0,V_1,\ldots,V_t)
$$

The drawdown is:

$$
\boxed{
DD_t=\frac{V_t}{M_t}-1
}
$$

The implementation is:

```python
running_peak = equity.cummax().clip(
    lower=initial_capital
)

drawdown = equity / running_peak - 1
```

Including the initial capital ensures that an immediate loss at the beginning of the backtest is correctly represented as a drawdown.

The maximum drawdown is:

$$
\boxed{
MDD=\min_t DD_t
}
$$

The engine reports maximum drawdown as a negative decimal value.

---

## 48. Calmar Ratio

The Calmar ratio compares annualized compound growth with the magnitude of the maximum historical drawdown.

$$
\boxed{
Calmar=
\frac{CAGR}{|MDD|}
}
$$

For:

$$
CAGR=12\%
$$

and:

$$
MDD=-20\%
$$

the ratio is:

$$
Calmar=\frac{0.12}{0.20}=0.60
$$

The implementation returns NaN when maximum drawdown is zero.

The engine calculates this ratio over the entire selected historical sample.

It does not impose a specific conventional three-year evaluation period.

---

## 49. Comparison of Performance Ratios

| Metric | Numerator | Risk denominator |
|---|---|---|
| Sharpe | Arithmetic excess return | Total volatility |
| Sortino | Arithmetic excess return | Downside deviation |
| Calmar | Compound annual growth | Maximum drawdown |

Each ratio measures a different aspect of historical strategy performance.

A strategy may have an attractive Sharpe ratio while still experiencing a substantial maximum drawdown.

No individual performance ratio provides a complete description of strategy risk.

---

## 50. Positive Days

The engine calculates:

$$
\boxed{
PositiveDays=
\frac{1}{N}
\sum_{t=1}^{N}
\mathbf{1}_{\{R_t>0\}}
}
$$

The implementation is:

```python
float((returns > 0).mean())
```

This statistic measures the proportion of observations with strictly positive strategy returns.

It is not the percentage of profitable completed trades.

When the risk-free rate is positive, days spent entirely in cash may count as positive days.

Consequently, this statistic must not be interpreted as a trade-level win rate.

---

## 51. Best and Worst Observations

The engine reports:

$$
R_{\text{best}}=\max_t R_t
$$

and:

$$
R_{\text{worst}}=\min_t R_t
$$

These statistics identify the largest positive and negative observation-period returns in the historical sample.

They do not estimate the largest possible future gain or loss.

The field names Best Day and Worst Day assume daily input observations.

---

## 52. Rolling Sharpe Ratio

A single full-period Sharpe ratio may conceal changes in historical strategy performance.

The engine therefore calculates a rolling Sharpe ratio using a 60-observation window.

$$
SR_t^{(60)}
=
\frac{
\overline{R-r_f}_{t,60}
}{
s_{R,t,60}
}
\sqrt{D}
$$

The implementation is:

```python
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
```

The first 59 observations do not have a complete rolling window.

Zero rolling standard deviations are replaced with NaN.

Unlike the full-period Sharpe calculation, this function does not apply the 1e-12 numerical tolerance.

---

## 53. Additional Trading Statistics

The engine calculates four additional strategy statistics.

### Total transaction costs

The cumulative monetary amount of modelled transaction costs.

### Total turnover

$$
\boxed{
Turnover_{\text{total}}
=
\sum_{t=1}^{N}|w_t-w_{t-1}|
}
$$

### Rebalancing events

$$
N_{\text{rebalance}}
=
\sum_{t=1}^{N}
\mathbf{1}_{\{\tau_t>10^{-10}\}}
$$

### Average gross exposure

$$
\boxed{
Exposure_{\text{gross}}
=
\frac{1}{N}
\sum_{t=1}^{N}|w_t|
}
$$

Rebalancing events are exposure changes, not necessarily completed trades.

Average gross exposure measures average absolute market exposure rather than average directional exposure.

---

## 54. Historical Backtest Interface

```python
run_backtest(
    prices,
    strategy="Moving Average Crossover",
    initial_capital=10000,
    transaction_cost=0.001,
    risk_free_rate=0.0,
    trading_days=252,
    **strategy_parameters
)
```

The function accepts a historical price series and optional strategy-specific parameters.

The input price series is converted to floating-point values, missing observations are removed and timestamps are sorted.

The engine requires at least three historical prices.

This provides at least two market return observations.

Duplicate timestamps and non-finite prices are rejected.

Initial capital must be positive.

Transaction costs must satisfy:

$$
0\leq c<1
$$

The annual risk-free rate must exceed -100%.

---

## 55. Historical Backtest Output

The function returns:

```python
{
    "history": df,
    "strategy_statistics": strategy_stats,
    "benchmark_statistics": benchmark_stats,
    "comparison": comparison
}
```

The history DataFrame contains:

| Column | Description |
|---|---|
| Price | Historical asset price |
| Market Return | Asset simple return |
| Signal | Desired exposure |
| Position | Lagged portfolio exposure |
| Turnover | Absolute exposure change |
| Transaction Cost | Proportional cost |
| Gross Strategy Return | Return before costs |
| Strategy Return | Return after costs |
| Benchmark Return | Passive benchmark return |
| Strategy Equity | Compounded strategy wealth |
| Benchmark Equity | Compounded benchmark wealth |
| Transaction Cost Amount | Monetary trading cost |
| Cumulative Costs | Accumulated trading costs |
| Strategy Drawdown | Strategy peak-to-trough decline |
| Benchmark Drawdown | Benchmark peak-to-trough decline |
| Rolling Sharpe 60D | Rolling risk-adjusted performance |

The output supports detailed inspection of historical portfolio accounting.

---

## 56. Multi-Strategy Comparison

The engine provides:

```python
compare_strategies(
    prices,
    initial_capital=10000,
    transaction_cost=0.001,
    risk_free_rate=0.0,
    trading_days=252,
    **strategy_parameters
)
```

The function evaluates every strategy in the predefined STRATEGIES list.

All strategies use the same historical price series, initial capital, transaction cost rate and risk-free rate.

The function returns:

```python
(
    pd.DataFrame(results).T,
    pd.DataFrame(equity_curves)
)
```

The first DataFrame contains strategy performance statistics.

The second DataFrame contains the corresponding equity curves.

This provides a consistent framework for comparing historical strategy behaviour.

---

## 57. Reproducible Synthetic Validation Data

The standalone validation uses a seeded NumPy random number generator:

```python
rng = np.random.default_rng(42)
```

It generates 750 normally distributed simple returns:

```python
synthetic_returns = rng.normal(
    0.0003,
    0.012,
    750
)
```

The synthetic price series is constructed as:

```python
synthetic_prices = pd.Series(
    100 * np.cumprod(
        1 + synthetic_returns
    ),
    index=pd.bdate_range(
        "2023-01-02",
        periods=750
    )
)
```

The fixed seed supports reproducibility.

The synthetic data are used for implementation validation rather than forecasting.

The generated price series is based on compounded normal simple returns, not an exact geometric Brownian motion simulation.

---

## 58. Validation Test 1 — Buy & Hold Benchmark

The first validation runs a Buy & Hold strategy without transaction costs.

```python
buy_hold = run_backtest(
    synthetic_prices,
    strategy="Buy & Hold",
    transaction_cost=0
)
```

The strategy equity curve must equal the benchmark equity curve.

```python
assert np.allclose(
    buy_hold["history"]["Strategy Equity"],
    buy_hold["history"]["Benchmark Equity"]
)
```

This checks the consistency of basic market exposure and compounding calculations.

---

## 59. Validation Test 2 — Signal Lag

The expected exposure is calculated independently from the generated signals.

```python
expected_positions = generate_signals(
    synthetic_prices
).shift(1).fillna(0)
```

The expected positions are compared with the positions returned by the backtest.

```python
assert np.allclose(
    history["Position"],
    expected_positions.loc[history.index]
)
```

This verifies the implemented one-observation lag convention.

It does not establish that all possible forms of data leakage have been eliminated.

---

## 60. Validation Test 3 — Transaction Costs

Two backtests are evaluated:

- A backtest without transaction costs.
- A backtest with a transaction cost rate of 0.001.

The final capital of the cost-adjusted strategy must not exceed the final capital of the otherwise identical cost-free strategy.

```python
assert (
    with_cost["strategy_statistics"]["Final Capital"]
    <= no_cost["strategy_statistics"]["Final Capital"]
)
```

This checks the direction of the transaction cost effect.

---

## 61. Validation Test 4 — Drawdown

The engine verifies that strategy drawdowns are non-positive.

```python
assert (
    history["Strategy Drawdown"] <= 0
).all()
```

For a positive equity series, wealth cannot exceed its own running maximum.

Therefore:

$$
DD_t\leq0
$$

This is a basic mathematical consistency condition.

---

## 62. Validation Test 5 — Future Data Independence

The engine generates signals using the original synthetic price series.

It then modifies observations from index 500 onward:

```python
modified_prices = synthetic_prices.copy()

modified_prices.iloc[500:] *= 2
```

Signals are recalculated.

The first 500 signals must remain unchanged:

```python
assert np.allclose(
    original_signals.iloc[:500],
    modified_signals.iloc[:500]
)
```

This checks that the default moving average signal does not depend on future price observations.

It is a targeted causality test rather than a comprehensive validation of every possible strategy or external data source.

---

## 63. Validation Test 6 — Multi-Strategy Comparison

The engine evaluates all available strategies:

```python
stats, curves = compare_strategies(
    synthetic_prices
)
```

The number of returned strategy rows must equal the number of predefined strategies.

```python
assert len(stats) == len(STRATEGIES)
```

The returned equity curves must contain finite values.

```python
assert np.isfinite(
    curves.to_numpy()
).all()
```

These checks validate basic multi-strategy output consistency.

---

## 64. Real Market Data Integration

The standalone demonstration optionally retrieves five years of Apple historical prices.

```python
market = get_market_data(
    "AAPL",
    period="5y"
)
```

All strategies are evaluated using:

```python
stats, curves = compare_strategies(
    market["Close"],
    initial_capital=10000,
    transaction_cost=0.001,
    risk_free_rate=0.03
)
```

The demonstration reports:

- Final capital.
- Total return.
- CAGR.
- Sharpe ratio.
- Maximum drawdown.

The real-market demonstration depends on external provider availability.

It is enclosed in an exception handler.

Successful execution of the standalone script therefore does not necessarily establish successful retrieval of real market data.

---

## 65. Research Example

```python
from engines.market.market_data import (
    get_market_data
)

from engines.trading.backtesting import (
    run_backtest
)

market = get_market_data(
    "AAPL",
    period="5y"
)

result = run_backtest(
    market["Close"],
    strategy="Moving Average Crossover",
    initial_capital=10000,
    transaction_cost=0.001,
    risk_free_rate=0.03,
    fast_window=20,
    slow_window=50,
    allow_short=False
)

print(result["comparison"])
```

This example evaluates a long-only trend-following strategy.

The result depends on the historical observations available at the time of execution.

No historical performance result is guaranteed to remain unchanged when the data provider updates its price history.

---

## 66. In-Sample and Out-of-Sample Evaluation

A strategy can appear attractive when its parameters are selected using the same historical sample on which performance is evaluated.

This creates a risk of overfitting.

A more rigorous research process separates data into:

### Training sample

Used to develop the strategy and estimate parameters.

### Validation sample

Used to compare alternative specifications.

### Test sample

Used for final out-of-sample evaluation.

Financial time series must generally be split chronologically rather than randomly.

The current engine evaluates strategies over the supplied historical sample.

It does not automatically implement training, validation or out-of-sample partitions.

---

## 67. Walk-Forward Analysis

Walk-forward analysis evaluates a strategy through repeated chronological training and testing periods.

A typical procedure is:

1. Estimate parameters using an initial historical window.
2. Freeze the selected parameters.
3. Evaluate the strategy on a subsequent period.
4. Advance the training and testing windows.
5. Repeat the procedure.
6. Combine the out-of-sample results.

This methodology can help evaluate parameter stability and reduce some forms of overfitting.

Walk-forward analysis is a proposed future extension.

It is not currently implemented in the backtesting engine.

---

## 68. Parameter Sensitivity

A robust strategy should not depend exclusively on a narrowly optimized parameter combination.

For a moving average strategy, performance can be evaluated across:

- Fast moving average windows.
- Slow moving average windows.
- Transaction cost assumptions.
- Risk-free rates.
- Market regimes.
- Historical sample periods.

A parameter sensitivity surface can be represented as:

$$
Performance=f(n_{\text{fast}},n_{\text{slow}})
$$

A broad region of acceptable performance may be more informative than a single isolated optimum.

However, repeated parameter searches increase the risk of data mining.

The current engine accepts configurable parameters but does not automatically perform parameter optimization or statistical multiple-testing adjustments.

---

## 69. Survivorship Bias and Selection Bias

Survivorship bias occurs when a historical study excludes assets that ceased to exist during the evaluation period.

Selection bias occurs when assets or strategies are selected using information that became available after the beginning of the historical sample.

For example, evaluating a currently successful company over its historical price series may introduce selection effects.

The current engine evaluates the user-supplied price series.

It does not reconstruct historical investable universes or delisted securities.

The reported results should therefore be interpreted as conditional historical simulations rather than unbiased estimates of universal strategy performance.

---

## 70. Market Impact and Execution Risk

The current transaction cost model is proportional to changes in portfolio exposure.

Institutional execution costs can also depend on:

- Order size.
- Available market depth.
- Trading volume.
- Volatility.
- Execution urgency.
- Bid-ask spreads.
- Market participation rate.

A more general cost model could be expressed as:

$$
C(q)=C_{\text{fixed}}+a|q|+b|q|^\gamma
$$

Where q is order size and the nonlinear component represents market impact.

Such execution modelling is not currently implemented.

The engine should not be used to estimate institutional trading capacity without additional market microstructure analysis.

---

## 71. Computational Complexity

Let N represent the number of historical observations.

Most signal generation and portfolio accounting operations require approximately:

$$
O(N)
$$

The mean reversion strategy explicitly iterates through the observations and also has linear complexity.

For M strategies, multi-strategy comparison requires approximately:

$$
O(MN)
$$

The current engine uses five strategies.

Historical output storage grows approximately linearly with the number of observations and strategies.

Vectorized NumPy and pandas operations support efficient historical research on conventional daily datasets.

---

## 72. Current Model Limitations

The current implementation does not include:

- Event-driven order execution.
- Intraday order book simulation.
- Explicit bid-ask execution prices.
- Market impact modelling.
- Dynamic borrowing spreads.
- Short borrow fees.
- Margin calls.
- Forced liquidation.
- Share-level portfolio accounting.
- Full weight-drift rebalancing costs.
- Mandatory terminal liquidation costs.
- Multi-asset portfolio construction.
- Historical investable universe reconstruction.
- Automatic frequency-aware annualization.
- Automated walk-forward analysis.
- Parameter optimization.
- Statistical significance testing.
- Multiple-testing corrections.
- Trade-level win rates.
- Live order execution.

The simplified exposure and financing assumptions should be considered when interpreting historical results.

---

## 73. Future Research

### Event-driven backtesting

Separate market data events, signal generation, orders, fills and portfolio accounting.

### Multi-asset portfolios

Introduce covariance matrices, asset allocation and portfolio-level risk constraints.

### Statistical arbitrage

Implement cointegration, pairs trading and stationary spread analysis.

### Advanced volatility targeting

Investigate EWMA, GARCH and alternative conditional volatility forecasts.

### Transaction cost modelling

Introduce spreads, commissions, financing costs and nonlinear market impact.

### Walk-forward validation

Evaluate parameter stability across sequential out-of-sample periods.

### Performance attribution

Separate directional exposure, cash remuneration, timing effects and execution costs.

### Statistical inference

Investigate bootstrap confidence intervals, probabilistic Sharpe ratios and deflated Sharpe ratios.

### Regime detection

Evaluate strategies across trending, mean-reverting and high-volatility environments.

### Portfolio optimization

Introduce minimum variance, risk parity and constrained portfolio allocation.

These are proposed research extensions rather than currently implemented functionalities.

---

## 74. Trading Desk Applications

The engine provides a foundation for discussing:

- Systematic signal construction.
- Trading strategy research.
- Exposure management.
- Historical portfolio simulation.
- Transaction cost sensitivity.
- Risk-adjusted performance.
- Drawdown control.
- Volatility-based position sizing.
- Model validation.
- Quantitative research limitations.

The engine demonstrates the integration of financial mathematics, statistical analysis and Python programming.

It is an educational quantitative research tool and not a production-ready trading system.

---

## 75. Academic References

- Sharpe, W. F. (1966). Mutual Fund Performance. Journal of Business, 39(1), 119–138.
- Sharpe, W. F. (1994). The Sharpe Ratio. Journal of Portfolio Management, 21(1), 49–58.
- Sortino, F. A. and Price, L. N. (1994). Performance Measurement in a Downside Risk Framework. Journal of Investing, 3(3), 59–64.
- Jegadeesh, N. and Titman, S. (1993). Returns to Buying Winners and Selling Losers: Implications for Stock Market Efficiency. Journal of Finance, 48(1), 65–91.
- Moskowitz, T. J., Ooi, Y. H. and Pedersen, L. H. (2012). Time Series Momentum. Journal of Financial Economics, 104(2), 228–250.
- Moreira, A. and Muir, T. (2017). Volatility-Managed Portfolios. Journal of Finance, 72(4), 1611–1644.
- Bailey, D. H. and López de Prado, M. (2014). The Deflated Sharpe Ratio: Correcting for Selection Bias, Backtest Overfitting, and Non-Normality. Journal of Portfolio Management, 40(5), 94–107.
- López de Prado, M. (2018). Advances in Financial Machine Learning. Wiley.
- Chan, E. P. (2009). Quantitative Trading: How to Build Your Own Algorithmic Trading Business. Wiley.
- Campbell, J. Y., Lo, A. W. and MacKinlay, A. C. (1997). The Econometrics of Financial Markets. Princeton University Press.

---

CN Quant Lab — Quantitative Methodology Series

Chapter 11 / 11
