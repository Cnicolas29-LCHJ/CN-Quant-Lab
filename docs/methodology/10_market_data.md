
# 10 — Real Market Data and Financial Analytics

## 1. Overview

The Real Market Data engine provides the connection between external financial market observations and the quantitative analytics developed within CN Quant Lab.

Source: `engines/market/market_data.py`

The engine implements:

- Historical financial data acquisition.
- Cross-asset market monitoring.
- Adjusted price series.
- Data cleaning and chronological alignment.
- Simple and logarithmic returns.
- Moving averages.
- Annualized realized volatility.
- Drawdown analysis.
- Risk-adjusted performance statistics.
- Option expiration retrieval.
- Option chain analysis.
- Bid-ask spread calculations.
- Provider-supplied implied volatility.
- Cross-asset correlation analysis.
- Historical return extraction for portfolio risk modelling.

The engine uses NumPy, pandas and yfinance.

It provides a common market data infrastructure for the market monitoring, portfolio risk and historical backtesting modules.

## 2. Market Data Architecture

The market data processing pipeline follows the sequence:

1. Select a financial instrument.
2. Retrieve historical observations.
3. Sort observations chronologically.
4. Remove duplicate timestamps.
5. Remove missing closing prices.
6. Calculate returns.
7. Calculate technical and statistical indicators.
8. Generate performance statistics.
9. Supply processed observations to downstream analytical engines.

This architecture separates data acquisition from financial modelling.

The quality of downstream quantitative analysis depends directly on the quality and consistency of the underlying market data.

## 3. Cross-Asset Market Universe

The predefined market universe contains 13 financial instruments and indicators.

| Asset class | Instrument | Yahoo Finance ticker |
|---|---|---|
| Equity | Apple | AAPL |
| Equity | Nvidia | NVDA |
| Equity | Microsoft | MSFT |
| Equity index | S&P 500 | ^GSPC |
| Equity index | Nasdaq 100 | ^NDX |
| Foreign exchange | EUR/USD | EURUSD=X |
| Foreign exchange | GBP/USD | GBPUSD=X |
| Foreign exchange | USD/JPY | JPY=X |
| Commodity futures | Gold | GC=F |
| Commodity futures | WTI Crude Oil | CL=F |
| Interest rates | US 10-Year Treasury Yield | ^TNX |
| Volatility index | VIX | ^VIX |
| Digital assets | Bitcoin | BTC-USD |

The predefined universe provides exposure to several major financial market categories.

The data retrieval function also accepts ticker symbols outside this predefined dictionary, subject to provider availability.

## 4. Asset Class Interpretation

Different financial instruments require different economic interpretations.

### Equities

Equity prices represent the market valuation of ownership interests in individual companies.

Equity returns may incorporate corporate actions and distributions when adjusted price series are used.

### Equity indices

Equity indices measure the performance of selected baskets of securities.

An index level is not necessarily the value of a directly investable asset.

Price indices and total return indices must be distinguished.

### Foreign exchange

Exchange rates represent the relative value of two currencies.

For EUR/USD, an increase generally indicates appreciation of the euro relative to the US dollar.

### Commodity futures

Commodity futures prices reflect the market valuation of contracts for future delivery.

They may differ from spot commodity prices because of financing, storage costs, convenience yield and contract maturity.

Provider-generated futures histories may also contain contract rollover effects.

### Interest rates

The US 10-year Treasury yield is a yield indicator rather than a bond price.

Percentage changes in the yield must not be interpreted as bond investment returns.

### Volatility indices

The VIX represents a market-based measure of expected S&P 500 volatility over approximately 30 days.

Changes in the VIX level are not equivalent to returns from a directly investable volatility portfolio.

### Digital assets

Bitcoin trades continuously, including weekends.

Its trading calendar differs from traditional equity markets.

These distinctions are important when comparing returns, annualized volatility and cross-asset correlations.

## 5. Historical Data Acquisition

The core historical market data function is:

```python
get_market_data(
    ticker,
    period="2y",
    interval="1d"
)
```

The implementation initializes a Yahoo Finance instrument:

```python
asset = yf.Ticker(ticker)
```

Historical data are retrieved using:

```python
df = asset.history(
    period=period,
    interval=interval,
    auto_adjust=True
)
```

The default observation period is two years.

The default sampling interval is one day.

Depending on the instrument and provider availability, the returned data may include:

- Open.
- High.
- Low.
- Close.
- Volume.
- Corporate action information.

The engine does not guarantee that every instrument provides identical data fields.

## 6. OHLCV Data

OHLCV is a standard financial market data representation.

| Field | Definition |
|---|---|
| Open | Opening price for the observation period |
| High | Highest price during the period |
| Low | Lowest price during the period |
| Close | Closing price for the period |
| Volume | Reported trading activity |

For conventional price observations:

$$
Low_t\leq Open_t\leq High_t
$$

$$
Low_t\leq Close_t\leq High_t
$$

OHLC observations can be represented using candlestick charts.

The candle body represents the difference between opening and closing prices.

The upper and lower shadows represent the observed price range.

Volume interpretation depends on the instrument and data provider.

For example, foreign exchange volume may not represent consolidated global market turnover.

## 7. Adjusted Market Prices

The engine requests:

```python
auto_adjust=True
```

For supported equity instruments, this adjusts historical prices according to the provider's corporate action methodology.

Corporate actions may include:

- Stock splits.
- Dividend distributions.
- Other applicable historical price adjustments.

Consider a two-for-one stock split.

An unadjusted price series might move from 100 to 50 even though the shareholder's economic ownership value has not declined by 50%.

Adjusted historical prices reduce artificial discontinuities caused by such events.

Adjusted prices are useful for historical return analysis.

However, adjusted historical OHLC values are not necessarily the original prices observed at the time of execution.

The exact adjustment methodology depends on the data provider and instrument.

## 8. Data Cleaning

Financial market datasets may contain:

- Missing observations.
- Duplicate timestamps.
- Incorrect chronological ordering.
- Non-finite values.
- Corporate action discontinuities.
- Inconsistent trading calendars.

The engine first checks whether the retrieved dataset is empty.

```python
if df.empty:

    raise ValueError(
        f"No market data available for {ticker}"
    )
```

It then sorts observations chronologically:

```python
df = df.sort_index()
```

Duplicate timestamps are removed while retaining the last observation:

```python
df = df[
    ~df.index.duplicated(keep="last")
]
```

Rows with missing closing prices are removed:

```python
df = df.dropna(subset=["Close"])
```

A second empty-data check ensures that valid closing price observations remain.

The engine does not perform comprehensive OHLC consistency checks, outlier detection or independent data verification.

## 9. Simple Returns

The simple return between two consecutive observations is:

$$
\boxed{
R_t=\frac{P_t}{P_{t-1}}-1
}
$$

Equivalently:

$$
R_t=
\frac{P_t-P_{t-1}}{P_{t-1}}
$$

The implementation uses:

```python
df["Returns"] = (
    df["Close"].pct_change()
)
```

For example, if the closing price increases from 100 to 105:

$$
R_t=\frac{105}{100}-1
$$

$$
R_t=5\%
$$

Simple returns provide a direct proportional interpretation of changes in price.

The first observation has no preceding price and therefore produces a missing return.

## 10. Logarithmic Returns

The logarithmic return is:

$$
\boxed{
\ell_t=
\ln\left(
\frac{P_t}{P_{t-1}}
\right)
}
$$

Equivalently:

$$
\ell_t=\ln(P_t)-\ln(P_{t-1})
$$

The relationship between simple and logarithmic returns is:

$$
\ell_t=\ln(1+R_t)
$$

$$
R_t=e^{\ell_t}-1
$$

The implementation uses:

```python
positive_close = df["Close"].where(
    df["Close"] > 0
)

df["Log Returns"] = (
    np.log(positive_close).diff()
)
```

Non-positive prices are replaced with missing values before logarithmic transformation.

This prevents invalid logarithms.

The corresponding simple return series is not automatically removed from the original DataFrame.

## 11. Simple versus Logarithmic Returns

For sufficiently small returns:

$$
\ln(1+R)
=
R-\frac{R^2}{2}
+\frac{R^3}{3}
-\cdots
$$

Therefore:

$$
\ell\approx R
$$

The approximation becomes less accurate as the magnitude of the return increases.

| Simple return | Logarithmic return |
|---:|---:|
| -50% | -69.31% |
| -20% | -22.31% |
| -5% | -5.13% |
| 0% | 0% |
| +5% | +4.88% |
| +20% | +18.23% |
| +50% | +40.55% |

Simple returns are intuitive for investment performance.

Logarithmic returns are particularly useful for statistical modelling and time aggregation.

## 12. Return Compounding

Simple returns compound multiplicatively.

For N consecutive observations:

$$
1+R_{\text{total}}
=
\prod_{t=1}^{N}(1+R_t)
$$

Therefore:

$$
R_{\text{total}}
=
\prod_{t=1}^{N}(1+R_t)-1
$$

Logarithmic returns aggregate additively:

$$
\ell_{\text{total}}
=
\sum_{t=1}^{N}\ell_t
$$

The total simple return can be recovered using:

$$
R_{\text{total}}
=
\exp\left(
\sum_{t=1}^{N}\ell_t
\right)-1
$$

Consider an asset that increases by 10% and subsequently decreases by 10%.

$$
R_{\text{total}}
=
1.10\times0.90-1
$$

$$
R_{\text{total}}=-1\%
$$

Equal positive and negative percentage changes do not cancel because they apply to different capital bases.

## 13. Simple Moving Averages

A simple moving average over a window of n observations is:

$$
\boxed{
SMA_n(t)
=
\frac{1}{n}
\sum_{j=0}^{n-1}P_{t-j}
}
$$

The engine calculates three moving averages:

```python
df["SMA 20"] = (
    df["Close"].rolling(20).mean()
)

df["SMA 50"] = (
    df["Close"].rolling(50).mean()
)

df["SMA 200"] = (
    df["Close"].rolling(200).mean()
)
```

For daily market observations:

| Indicator | Conventional interpretation |
|---|---|
| SMA 20 | Short-term trend |
| SMA 50 | Intermediate-term trend |
| SMA 200 | Long-term trend |

These are observation-count windows rather than fixed calendar periods.

With daily equity data, 20 observations represent approximately one trading month.

## 14. Moving Average Interpretation

A moving average smooths short-term price fluctuations.

When the current price exceeds its moving average, the asset may be trading above its recent historical average.

When the current price is below its moving average, the opposite is true.

A moving average crossover occurs when a shorter moving average crosses a longer moving average.

A bullish crossover may be represented by:

$$
SMA_{\text{short}}
>
SMA_{\text{long}}
$$

A bearish crossover may be represented by:

$$
SMA_{\text{short}}
<
SMA_{\text{long}}
$$

Moving averages are lagging indicators.

They describe historical price behaviour and do not guarantee future returns.

The market data engine calculates indicators but does not execute trading decisions.

Trading signal generation is implemented separately in the Backtesting engine.

## 15. Rolling Window Warm-Up

A rolling indicator requires sufficient historical observations.

For a 200-observation moving average, the first 199 observations do not have a complete rolling window.

The current implementation uses pandas' default full-window requirement.

Consequently, early observations contain missing indicator values.

Similarly, a 20-observation realized volatility calculation requires 20 valid return observations.

The engine does not replace these missing indicator values with artificial estimates.

Downstream strategies must handle the warm-up period appropriately.

## 16. Realized Volatility

Realized volatility measures historical variability in asset returns.

The engine estimates volatility using the rolling sample standard deviation of logarithmic returns.

For n observations:

$$
\bar{\ell}
=
\frac{1}{n}
\sum_{i=1}^{n}\ell_i
$$

The sample variance is:

$$
s_{\ell}^{2}
=
\frac{1}{n-1}
\sum_{i=1}^{n}
(\ell_i-\bar{\ell})^2
$$

The sample standard deviation is:

$$
s_{\ell}=
\sqrt{s_{\ell}^{2}}
$$

For daily observations, annualized realized volatility is estimated as:

$$
\boxed{
\sigma_{\text{annual}}
=
s_{\ell}\sqrt{252}
}
$$

The current implementation uses the pandas rolling standard deviation convention, with ddof equal to one.

This is a rolling close-to-close volatility estimator.

It is distinct from high-frequency realized variance estimators based on sums of intraday squared returns.

## 17. Realized Volatility Implementation

The engine calculates two rolling volatility estimates.

```python
df["Realized Volatility 20D"] = (
    df["Log Returns"]
    .rolling(20)
    .std()
    * np.sqrt(252)
)
```

```python
df["Realized Volatility 60D"] = (
    df["Log Returns"]
    .rolling(60)
    .std()
    * np.sqrt(252)
)
```

The 20-observation estimator responds more quickly to recent market movements.

The 60-observation estimator incorporates a longer historical sample and generally produces a smoother estimate.

A shorter estimation window may react faster to changing market conditions but can have greater sampling uncertainty.

A longer estimation window may be statistically more stable under stationary conditions but slower to reflect regime changes.

## 18. Volatility Annualization

If return increments are uncorrelated and have constant variance:

$$
\operatorname{Var}
\left(
\sum_{t=1}^{D}R_t
\right)
=
D\sigma_d^2
$$

Therefore:

$$
\sigma_{\text{annual}}
=
\sigma_d\sqrt{D}
$$

For daily volatility of 1%:

$$
\sigma_{\text{annual}}
=
0.01\sqrt{252}
$$

$$
\sigma_{\text{annual}}
\approx15.87\%
$$

The rolling volatility indicators use a fixed annualization factor of 252.

This is a conventional approximation for daily equity market observations.

It is not automatically appropriate for:

- Intraday observations.
- Weekly observations.
- Monthly observations.
- Continuously traded cryptocurrency markets.

Although the historical data function accepts alternative intervals, its rolling volatility labels and annualization factor are not dynamically adjusted to those intervals.

## 19. Realized versus Implied Volatility

Realized volatility is estimated from observed historical price movements.

Implied volatility is inferred from option market prices under a specified pricing model.

| Characteristic | Realized volatility | Implied volatility |
|---|---|---|
| Data source | Historical returns | Option prices |
| Orientation | Backward-looking | Market-implied |
| Methodology | Statistical estimation | Pricing model inversion |
| Main application | Risk estimation | Derivatives valuation |
| Main limitation | Historical dependence | Model and quote dependence |

The difference between implied and subsequently realized variance is relevant to volatility risk premium research.

However, a difference between current implied volatility and past realized volatility does not by itself establish a profitable trading opportunity.

Transaction costs, hedging errors, jumps and future volatility uncertainty must also be considered.

## 20. Drawdown Analysis

Drawdown measures the decline in an asset price or portfolio value relative to its previous historical peak.

Define the running maximum:

$$
M_t=
\max_{u\leq t}P_u
$$

The drawdown at time t is:

$$
\boxed{
DD_t=
\frac{P_t}{M_t}-1
}
$$

For a strictly positive price series:

$$
DD_t\leq0
$$

A drawdown of zero indicates that the asset is at its running historical maximum.

A negative drawdown indicates that the asset is below its previous peak.

The engine calculates:

```python
df["Drawdown"] = (
    df["Close"]
    / df["Close"].cummax()
    - 1
)
```

## 21. Maximum Drawdown

The maximum drawdown is the most negative observed drawdown:

$$
\boxed{
MDD=
\min_t DD_t
}
$$

Consider the following price series:

| Observation | Price | Running maximum | Drawdown |
|---|---:|---:|---:|
| 1 | 100 | 100 | 0% |
| 2 | 120 | 120 | 0% |
| 3 | 108 | 120 | -10% |
| 4 | 90 | 120 | -25% |
| 5 | 114 | 120 | -5% |
| 6 | 125 | 125 | 0% |

The maximum drawdown is:

$$
MDD=-25\%
$$

Maximum drawdown captures the largest observed peak-to-trough decline within the selected sample.

It is dependent on the observation period.

It is not a forecast of the maximum possible future loss.

## 22. Recovery Mathematics

A percentage loss requires a larger percentage gain to recover the original capital.

If the initial loss magnitude is d:

$$
P_1=P_0(1-d)
$$

The required recovery return g satisfies:

$$
P_0=P_1(1+g)
$$

Therefore:

$$
\boxed{
g=\frac{d}{1-d}
}
$$

| Drawdown magnitude | Required recovery |
|---:|---:|
| 10% | 11.11% |
| 20% | 25.00% |
| 30% | 42.86% |
| 40% | 66.67% |
| 50% | 100.00% |
| 75% | 300.00% |

This asymmetry explains why drawdown management is important in portfolio construction and trading strategy evaluation.

Recovery calculations are explanatory mathematics rather than a separately returned engine statistic.

## 23. Market Statistics

The market statistics function is:

```python
market_statistics(
    df,
    risk_free_rate=0.0,
    trading_days=252
)
```

Before calculating statistics, the function removes infinite and missing simple returns.

```python
returns = (
    df["Returns"]
    .replace([np.inf, -np.inf], np.nan)
    .dropna()
)
```

At least two valid return observations are required.

The function calculates:

- Last closing price.
- Last valid simple return.
- Total return.
- Annualized arithmetic return.
- Annualized volatility.
- Sharpe ratio.
- Maximum drawdown.
- Best observed return.
- Worst observed return.
- Number of valid return observations.

The function assumes that the supplied DataFrame contains the required columns.

## 24. Arithmetic Annualized Return

The arithmetic mean return is:

$$
\bar{R}
=
\frac{1}{N}
\sum_{t=1}^{N}R_t
$$

The annualized arithmetic return is:

$$
\boxed{
R_{\text{annual,arith}}
=
D\bar{R}
}
$$

Where D is the number of observations per year.

The implementation uses:

```python
annual_return = (
    returns.mean() * trading_days
)
```

For an average daily return of 0.05%:

$$
R_{\text{annual,arith}}
=
0.0005\times252
$$

$$
R_{\text{annual,arith}}
=
12.6\%
$$

This is an arithmetic annualization.

It is not the compound annual growth rate.

## 25. Geometric Return and CAGR

The geometric mean return is:

$$
R_g
=
\left[
\prod_{t=1}^{N}(1+R_t)
\right]^{1/N}-1
$$

The compound annual growth rate can be expressed as:

$$
\boxed{
CAGR=
\left(
\frac{P_N}{P_0}
\right)^{D/N}-1
}
$$

This observation-based formula assumes a consistent annualization convention.

Arithmetic and geometric returns differ because of compounding.

Under suitable small-return approximations:

$$
g\approx\mu-\frac{\sigma^2}{2}
$$

This relationship illustrates the effect of return variability on compound growth.

The current market statistics function reports annualized arithmetic return rather than CAGR.

CAGR is calculated separately within the Backtesting engine.

## 26. Total Return

The total price-series return is:

$$
\boxed{
R_{\text{total}}
=
\frac{P_{\text{last}}}
{P_{\text{first}}}
-1
}
$$

The implementation uses:

```python
total_return = (
    df["Close"].iloc[-1]
    / df["Close"].iloc[0]
    - 1
)
```

For an adjusted equity price series, the resulting return reflects the provider's adjustment methodology.

For an uninvestable index or yield indicator, the same formula represents a proportional change in the observed series.

It should not automatically be interpreted as an investable total return.

## 27. Annualized Volatility

The market statistics function calculates:

```python
annual_volatility = (
    returns.std()
    * np.sqrt(trading_days)
)
```

Mathematically:

$$
\boxed{
\sigma_{\text{annual}}
=
s_R\sqrt{D}
}
$$

Here, s_R is the sample standard deviation of simple returns.

This differs slightly from the rolling realized volatility indicators, which use logarithmic returns.

The two estimates may be similar for small price changes but can diverge for highly volatile instruments.

The distinction should be preserved when interpreting the reported statistics.

## 28. Sharpe Ratio

The Sharpe ratio measures excess return per unit of return volatility.

The annualized arithmetic formulation is:

$$
\boxed{
SR=
\frac{
R_{\text{annual,arith}}-r_f
}{
\sigma_{\text{annual}}
}
}
$$

Where:

- R_annual,arith is the annualized arithmetic return.
- r_f is the annual risk-free rate.
- sigma_annual is annualized return volatility.

The implementation uses:

```python
sharpe = (
    (annual_return - risk_free_rate)
    / annual_volatility
    if annual_volatility > 0
    else np.nan
)
```

The risk-free rate must be expressed as an annual decimal rate.

For example:

$$
R_{\text{annual}}=12\%
$$

$$
r_f=3\%
$$

$$
\sigma_{\text{annual}}=18\%
$$

Then:

$$
SR=
\frac{0.12-0.03}{0.18}
$$

$$
\boxed{
SR=0.50
}
$$

The engine returns NaN when the calculated volatility is zero.

## 29. Sharpe Ratio Limitations

The Sharpe ratio treats positive and negative return variability symmetrically.

It does not explicitly distinguish:

- Downside volatility.
- Extreme tail losses.
- Maximum drawdown.
- Negative skewness.
- Liquidity risk.
- Nonlinear derivative exposures.

Historical Sharpe ratios are also subject to estimation uncertainty.

Serial correlation can invalidate conventional square-root-of-time annualization.

A further numerical limitation is that the current market statistics function checks whether volatility is strictly greater than zero.

Extremely small positive floating-point volatility values may therefore produce unrealistically large Sharpe ratios.

A numerical tolerance could improve robustness in a future version.

## 30. Market Statistics Output

The returned dictionary contains:

| Field | Interpretation |
|---|---|
| Last Price | Final closing observation |
| Daily Return | Last valid simple return |
| Total Return | Change between first and final closing observations |
| Annualized Arithmetic Return | Mean return multiplied by annualization factor |
| Annualized Volatility | Sample standard deviation annualized |
| Sharpe Ratio | Annualized excess return divided by volatility |
| Maximum Drawdown | Minimum recorded drawdown |
| Best Daily Return | Maximum valid simple return |
| Worst Daily Return | Minimum valid simple return |
| Observations | Number of valid simple returns |

The daily labels assume daily input data.

If a different sampling interval is used, these fields represent the corresponding observation-period returns rather than necessarily daily returns.

## 31. Option Expiration Retrieval

The option expiration function is:

```python
get_option_expirations(ticker)
```

The implementation retrieves the provider's available expiration dates:

```python
asset = yf.Ticker(ticker)

expirations = list(asset.options)
```

If no expiration dates are available, the function raises a ValueError.

Available expirations depend on:

- The underlying instrument.
- Listed derivatives markets.
- Provider coverage.
- Data availability.
- The date of the request.

The engine does not construct an independent exchange contract calendar.

## 32. Option Chain Acquisition

The option chain function is:

```python
get_option_chain(
    ticker,
    expiration
)
```

The implementation retrieves:

```python
chain = asset.option_chain(expiration)
```

Calls and puts are copied into separate DataFrames.

Each observation is labelled with its option type.

```python
calls["Option Type"] = "call"

puts["Option Type"] = "put"
```

The two datasets are combined:

```python
df = pd.concat(
    [calls, puts],
    ignore_index=True
)
```

The selected expiration is added to the resulting DataFrame.

The original provider fields are retained.

Depending on availability, these fields may include strike, bid, ask, last price, volume, open interest and implied volatility.

## 33. Bid and Ask Prices

The bid is the quoted price at which a buyer is willing to purchase an instrument.

The ask is the quoted price at which a seller is willing to sell an instrument.

For an ordinary non-crossed quote:

$$
Bid\leq Ask
$$

A market participant purchasing an option may execute near the ask.

A market participant selling an option may execute near the bid.

Actual execution depends on market conditions, available size and order type.

The difference between bid and ask is an important indicator of transaction friction.

## 34. Quote Validation

The engine applies the following quote validity conditions:

```python
valid_quotes = (
    (df["bid"] >= 0)
    & (df["ask"] > 0)
    & (df["ask"] >= df["bid"])
)
```

A valid quote must satisfy:

$$
Bid\geq0
$$

$$
Ask>0
$$

$$
Ask\geq Bid
$$

The engine therefore excludes negative bids, non-positive asks and crossed quotes from its midpoint and spread calculations.

Invalid observations remain in the DataFrame.

Their calculated midpoint and spread values are represented by missing values.

These checks do not establish that a quote is current, executable or sufficiently liquid.

## 35. Mid Price

The midpoint is:

$$
\boxed{
P_{\text{mid}}
=
\frac{Bid+Ask}{2}
}
$$

The implementation uses:

```python
df["Mid Price"] = (
    (df["bid"] + df["ask"]) / 2
).where(valid_quotes)
```

For example:

$$
Bid=4.80
$$

$$
Ask=5.20
$$

Then:

$$
P_{\text{mid}}=5.00
$$

The midpoint is a useful reference for theoretical valuation comparisons.

It is not a guaranteed execution price.

## 36. Absolute Bid-Ask Spread

The absolute bid-ask spread is:

$$
\boxed{
Spread=Ask-Bid
}
$$

The implementation uses:

```python
df["Bid Ask Spread"] = (
    df["ask"] - df["bid"]
).where(valid_quotes)
```

For the previous example:

$$
Spread=5.20-4.80
$$

$$
Spread=0.40
$$

A wider spread may indicate greater execution uncertainty or lower liquidity.

However, spread width alone is not a complete liquidity measure.

## 37. Relative Bid-Ask Spread

The relative spread is:

$$
\boxed{
Spread_{\text{relative}}
=
\frac{Ask-Bid}{P_{\text{mid}}}
}
$$

The implementation uses:

```python
df["Relative Spread"] = (
    df["Bid Ask Spread"]
    / df["Mid Price"]
)
```

For the previous example:

$$
Spread_{\text{relative}}
=
\frac{0.40}{5.00}
$$

$$
Spread_{\text{relative}}=8\%
$$

The engine stores relative spreads in decimal form.

A value of 0.08 corresponds to 8%.

Relative spreads facilitate comparisons between instruments with different price levels.

## 38. Liquidity and Execution Costs

Consider two options:

| Instrument | Bid | Ask | Mid | Relative spread |
|---|---:|---:|---:|---:|
| Option A | 9.95 | 10.05 | 10.00 | 1% |
| Option B | 0.40 | 0.60 | 0.50 | 40% |

Option B has a smaller absolute spread but a substantially larger relative spread.

This illustrates why absolute spread comparisons can be misleading.

If an instrument is purchased at the ask and immediately sold at the bid, assuming unchanged quotes and available execution size, the gross round-trip loss is approximately the bid-ask spread.

For 100 units of Option B:

$$
Cost=
100(0.60-0.40)
$$

$$
Cost=20
$$

This calculation excludes commissions, exchange fees and market impact.

The current market data engine calculates spread indicators but does not simulate actual option order execution.

## 39. Provider-Supplied Implied Volatility

The option chain contains a provider-supplied implied volatility field.

The engine converts this field into percentage units:

```python
df["Implied Volatility (%)"] = (
    df["impliedVolatility"] * 100
)
```

For example:

$$
\sigma_{\text{provider}}=0.25
$$

corresponds to:

$$
25\%
$$

This implied volatility is retrieved from the data provider.

It is not independently calculated by the CN Quant Lab implied volatility solver within this function.

The provider's exact pricing assumptions, quote selection and numerical inversion methodology are not verified by the engine.

## 40. Market Implied Volatility Smile

For a fixed expiration, implied volatility observations can be compared across option strikes.

The resulting relationship is commonly described as a volatility smile or volatility skew:

$$
\sigma_{\text{imp}}=f(K,T)
$$

The market data module provides observed option-chain implied volatility fields.

These can be visualized across strikes.

The synthetic Volatility Surface engine is conceptually distinct.

| Synthetic volatility surface | Market option chain |
|---|---|
| Model-generated volatility | Provider-supplied implied volatility |
| Controlled parameter assumptions | Observed market data |
| Known synthetic pricing inputs | Potentially incomplete quote information |
| Numerical inversion validation | Market data quality considerations |

The market data function does not independently enforce volatility surface no-arbitrage conditions.

## 41. Option Chain Data Quality

Option market observations may contain:

- Stale quotes.
- Zero bids.
- Wide bid-ask spreads.
- Missing implied volatility.
- Inactive contracts.
- Inconsistent timestamps.
- Limited available size.
- Provider calculation anomalies.

The current engine validates basic bid and ask relationships.

It does not explicitly filter contracts according to:

- Quote age.
- Minimum trading volume.
- Minimum open interest.
- Maximum relative spread.
- Implied volatility bounds.
- Put-call parity.
- Static arbitrage constraints.

Such filters could improve the reliability of future market volatility surface calibration.

## 42. Cross-Asset Correlation

Correlation measures the strength and direction of linear statistical dependence between two return series.

For random variables X and Y:

$$
\boxed{
\rho_{X,Y}
=
\frac{
\operatorname{Cov}(X,Y)
}{
\sigma_X\sigma_Y
}
}
$$

For nondegenerate variables:

$$
-1\leq\rho_{X,Y}\leq1
$$

Interpretation:

- Positive correlation indicates a tendency to move in the same direction.
- Negative correlation indicates a tendency to move in opposite directions.
- Zero correlation indicates no linear dependence.

Zero correlation does not necessarily imply statistical independence.

## 43. Pearson Sample Correlation

For paired return observations:

$$
\widehat{\rho}_{X,Y}
=
\frac{
\sum_{t=1}^{N}
(X_t-\bar{X})(Y_t-\bar{Y})
}{
\sqrt{
\sum_{t=1}^{N}(X_t-\bar{X})^2
}
\sqrt{
\sum_{t=1}^{N}(Y_t-\bar{Y})^2
}
}
$$

The engine uses pandas' default Pearson correlation methodology.

```python
aligned_returns.corr()
```

The correlation matrix is symmetric.

For nonconstant return series, its diagonal elements equal one.

Constant return series can produce undefined correlation values.

## 44. Timezone Normalization

Different financial markets may use different timezone conventions.

Before constructing the correlation dataset, the engine removes timezone information when present.

```python
if series.index.tz is not None:

    series.index = (
        series.index.tz_localize(None)
    )
```

It then normalizes timestamps to their calendar dates.

```python
series.index = (
    series.index.normalize()
)
```

This facilitates date-based alignment across instruments.

However, removing timezone information does not convert observations to a common UTC timestamp.

Different markets may close at different times on the same calendar date.

Consequently, date alignment does not guarantee perfectly synchronized economic information.

## 45. Trading Calendar Alignment

The correlation function retrieves historical returns for each requested ticker.

```python
returns[ticker] = series
```

The individual return series are combined:

```python
aligned_returns = (
    pd.DataFrame(returns)
    .dropna()
)
```

Only dates containing valid observations for every selected instrument are retained.

This is a complete-case alignment methodology.

For example:

| Date | Equity | FX | Bitcoin |
|---|---|---|---|
| Friday | Available | Available | Available |
| Saturday | Missing | Missing | Available |
| Sunday | Missing | Missing | Available |
| Monday | Available | Available | Available |

Saturday and Sunday are excluded from the combined correlation dataset.

This avoids directly correlating unmatched observations.

However, Monday returns may cover different elapsed periods across instruments because of different trading calendars.

## 46. Correlation Matrix

For N instruments, the correlation matrix is:

$$
C=
\begin{pmatrix}
1 & \rho_{12} & \cdots & \rho_{1N}\\
\rho_{21} & 1 & \cdots & \rho_{2N}\\
\vdots & \vdots & \ddots & \vdots\\
\rho_{N1} & \rho_{N2} & \cdots & 1
\end{pmatrix}
$$

The function returns both the aligned return observations and the correlation matrix.

```python
return (
    aligned_returns,
    aligned_returns.corr()
)
```

Returning the aligned observations supports transparent inspection of the data used in the statistical calculation.

At least two overlapping observations are required.

A larger sample is generally necessary for statistically meaningful correlation estimation.

## 47. Correlation and Portfolio Diversification

For a two-asset portfolio:

$$
R_P=w_1R_1+w_2R_2
$$

Portfolio variance is:

$$
\boxed{
\sigma_P^2
=
w_1^2\sigma_1^2
+
w_2^2\sigma_2^2
+
2w_1w_2\rho_{12}\sigma_1\sigma_2
}
$$

Consider an equally weighted portfolio of two assets, each with annualized volatility of 20%.

| Correlation | Portfolio volatility |
|---:|---:|
| +1.0 | 20.00% |
| +0.5 | 17.32% |
| 0.0 | 14.14% |
| -0.5 | 10.00% |
| -1.0 | 0.00% |

The final case represents an idealized perfect negative correlation assumption.

Diversification benefits depend on the stability of correlations and the magnitude of individual exposures.

The market data engine estimates correlations.

It does not currently feed these correlations into a multi-asset portfolio VaR calculation.

## 48. Correlation Limitations

Historical correlations are not constant.

They may change because of:

- Monetary policy.
- Economic growth expectations.
- Market volatility.
- Liquidity conditions.
- Financial crises.
- Structural market changes.

Pearson correlation measures linear dependence.

It may fail to capture nonlinear relationships and extreme tail dependence.

Additional limitations of the current implementation include:

- Date-based rather than synchronized timestamp alignment.
- Complete-case observation removal.
- No explicit currency conversion.
- No rolling correlation estimator.
- No correlation confidence intervals.
- No dynamic correlation model.

Historical correlation should not be interpreted as a guaranteed future relationship.

## 49. Historical Returns for Portfolio Risk

The risk integration function is:

```python
get_historical_returns(
    ticker,
    period="5y"
)
```

The default historical estimation period is five years.

The function retrieves the historical market dataset and extracts simple returns.

```python
returns = (
    df["Returns"]
    .replace([np.inf, -np.inf], np.nan)
    .dropna()
    .to_numpy()
)
```

It then rejects returns at or below -100%.

```python
if np.any(returns <= -1):

    raise ValueError(
        "Returns incompatible with GBM risk model."
    )
```

The condition ensures compatibility with subsequent logarithmic return conversion:

$$
\ln(1+R_t)
$$

This transformation requires:

$$
R_t>-1
$$

The function returns a NumPy array of valid simple returns.

## 50. Integration with Historical VaR

The historical risk engine can use observed market returns rather than synthetic returns.

An example workflow is:

```python
from engines.market.market_data import (
    get_historical_returns
)

from engines.risk.portfolio_risk import (
    historical_var
)

returns = get_historical_returns(
    "AAPL",
    period="5y"
)

legs = [
    ("stock", 100, 100)
]

result = historical_var(
    legs,
    historical_returns=returns,
    S=100,
    horizon_days=10,
    confidence=0.99
)
```

The historical risk engine aggregates daily returns over the selected horizon and applies the resulting shocks to the current portfolio.

The spot price in this example is hypothetical.

The historical return sample is retrieved from the market data provider.

This distinction allows controlled risk analysis using observed historical return patterns.

## 51. Integration with Historical Backtesting

The market data engine supplies the historical price and return observations required by the Backtesting engine.

The analytical workflow is:

1. Retrieve historical adjusted prices.
2. Calculate market returns.
3. Generate trading signals.
4. Lag signals before applying them to subsequent returns.
5. Calculate strategy exposure.
6. Incorporate transaction cost assumptions.
7. Construct the strategy equity curve.
8. Evaluate performance and risk statistics.

The market data engine itself does not execute this backtesting procedure.

The Backtesting engine is documented separately in Chapter 11.

## 52. Data Leakage and Look-Ahead Bias

Look-ahead bias occurs when a historical strategy uses information that would not have been available at the time of the simulated decision.

For example, a trading signal calculated using today's closing price cannot automatically be assumed executable before that closing price becomes available.

Rolling indicators must use only current and preceding observations.

The current market data implementation uses backward-looking rolling windows.

However, preventing look-ahead bias also requires appropriate execution timing in the downstream trading strategy.

Additional concerns include:

- Retrospectively adjusted prices.
- Revised historical data.
- Survivorship bias.
- Instrument selection based on future information.
- Parameter optimization using the full evaluation sample.

The market data engine is not a point-in-time institutional research database.

## 53. Data Frequency and Annualization Risk

The historical data function supports configurable sampling intervals.

Nevertheless, several calculated fields assume daily observations.

For example:

```python
np.sqrt(252)
```

is hard-coded in both rolling realized volatility indicators.

The appropriate annualization factor depends on the observation frequency.

| Frequency | Illustrative observations per year |
|---|---:|
| Daily equities | 252 |
| Weekly | 52 |
| Monthly | 12 |
| Daily continuously traded assets | 365 |

The correct convention depends on the instrument, market calendar and modelling objective.

The market statistics function accepts a configurable annualization factor.

The rolling volatility calculations do not.

Dynamic frequency-aware annualization is therefore a potential future improvement.

## 54. Computational Complexity

Let N represent the number of historical observations.

Return calculations require approximately:

$$
O(N)
$$

Running maximum and drawdown calculations require approximately:

$$
O(N)
$$

Rolling indicators can be calculated efficiently using pandas' optimized rolling operations.

For M aligned assets and N observations, pairwise correlation calculations require approximately:

$$
O(NM^2)
$$

The correlation matrix requires approximately:

$$
O(M^2)
$$

storage.

External data retrieval introduces additional network latency.

Actual execution time therefore depends on both computational workload and provider response time.

## 55. Python Implementation: Historical Data

```python
get_market_data(
    ticker,
    period="2y",
    interval="1d"
)
```

The returned DataFrame contains the available original provider fields and the following calculated columns:

| Calculated column | Methodology |
|---|---|
| Returns | Percentage price changes |
| Log Returns | Differences in logarithmic prices |
| SMA 20 | 20-observation moving average |
| SMA 50 | 50-observation moving average |
| SMA 200 | 200-observation moving average |
| Realized Volatility 20D | Annualized rolling log-return standard deviation |
| Realized Volatility 60D | Annualized rolling log-return standard deviation |
| Drawdown | Price relative to running maximum |

The original chronological index is preserved after sorting, duplicate removal and missing-close filtering.

## 56. Python Implementation: Market Statistics

```python
market_statistics(
    df,
    risk_free_rate=0.0,
    trading_days=252
)
```

The function returns a dictionary of scalar market performance statistics.

The function requires at least two valid return observations.

The risk-free rate and annualization factor must be selected consistently with the return frequency and analytical objective.

## 57. Python Implementation: Option Data

```python
get_option_expirations(ticker)
```

Returns a list of available expiration dates.

```python
get_option_chain(
    ticker,
    expiration
)
```

Returns a combined call and put DataFrame containing the original provider fields and additional calculated columns:

- Option Type.
- Expiration.
- Mid Price.
- Bid Ask Spread.
- Relative Spread.
- Implied Volatility (%).

The function does not independently calculate implied volatility or validate option exercise style.

## 58. Python Implementation: Correlation

```python
market_correlation(
    tickers,
    period="1y"
)
```

The function returns:

```python
(
    aligned_returns,
    correlation_matrix
)
```

The default correlation estimation period is one year.

All selected instruments are aligned by normalized calendar date.

At least two overlapping observations are required.

## 59. Numerical Validation

The standalone validation retrieves two years of Apple historical market data.

```python
ticker = "AAPL"

df = get_market_data(
    ticker,
    period="2y"
)
```

The validation calculates market statistics and checks:

```python
assert len(df) > 20

assert df["Close"].notna().all()

assert stats["Annualized Volatility"] >= 0

assert stats["Maximum Drawdown"] <= 0
```

These assertions verify selected basic data and mathematical consistency conditions.

They do not establish that the external observations are complete or independently accurate.

The demonstration depends on external provider availability.

## 60. Optional Option Chain Validation

The standalone demonstration also attempts to retrieve available option expirations and an option chain.

```python
expirations = get_option_expirations(
    ticker
)

chain = get_option_chain(
    ticker,
    expirations[0]
)
```

The demonstration checks:

```python
assert not chain.empty
```

The option data demonstration is enclosed in a broad exception handler.

If an exception occurs, the program prints an availability message.

Because the handler catches Exception, it can also catch assertion failures and other implementation errors.

Consequently, successful execution of the standalone script does not necessarily establish successful option chain validation.

## 61. Automated Testing and External Data

The project includes automated engine tests using controlled and mocked market data.

Mocked provider responses allow testing without requiring a live external connection.

Relevant validation objectives include:

- Correct return calculations.
- Chronological sorting.
- Duplicate timestamp removal.
- Missing observation handling.
- Moving average calculations.
- Volatility calculations.
- Drawdown calculations.
- Market statistics.
- Quote validation.
- Option spread calculations.
- Correlation alignment.
- Historical return extraction.

Offline testing improves reproducibility.

It does not verify the ongoing availability, accuracy or completeness of the external market data service.

## 62. Trading Applications

Market data analytics can support:

### Trend monitoring

Compare current prices with historical moving averages.

### Volatility monitoring

Evaluate changes in recent realized volatility.

### Drawdown monitoring

Identify declines from previous market peaks.

### Cross-asset analysis

Investigate relationships between equities, currencies, commodities and other market indicators.

### Options market analysis

Compare available strikes, expirations, implied volatility and bid-ask spreads.

### Historical strategy research

Provide historical observations for systematic strategy evaluation.

The engine is an analytical research tool rather than an order execution platform.

## 63. Structuring Applications

Option chain information can support preliminary derivatives research.

Potential applications include:

- Comparing strikes.
- Investigating expiration availability.
- Examining implied volatility skew.
- Assessing quoted option spreads.
- Comparing theoretical and observed option prices.
- Exploring the liquidity characteristics of potential option combinations.

Institutional structuring requires additional information, including executable quotes, contract specifications, funding assumptions and counterparty considerations.

These requirements are outside the current market data engine.

## 64. Market Data Provider Limitations

The engine uses yfinance to retrieve Yahoo Finance data.

It is not connected to an institutional real-time exchange feed.

Potential limitations include:

- Delayed observations.
- Missing instruments.
- Incomplete historical coverage.
- API changes.
- Temporary service failures.
- Inconsistent data availability.
- Provider-specific adjustment methodologies.
- Rate limits.
- Differences between displayed and executable market prices.

The engine does not guarantee real-time market data.

The Bloomberg-inspired terminal interface should not be interpreted as a Bloomberg data connection or affiliation.

## 65. Current Model Limitations

The current implementation does not include:

- Institutional real-time data feeds.
- Independent exchange data reconciliation.
- Historical order book reconstruction.
- Tick-level execution simulation.
- Automatic frequency-aware rolling annualization.
- Point-in-time fundamental datasets.
- Comprehensive corporate action verification.
- Futures rollover adjustment modelling.
- Cross-currency portfolio return conversion.
- Yield-to-bond-return conversion.
- Dynamic correlation estimation.
- Automated option surface calibration.
- Comprehensive option liquidity filtering.
- Statistical confidence intervals for market indicators.

The engine is intended for educational financial analytics and quantitative research.

Results must be interpreted according to instrument characteristics and provider limitations.

## 66. Further Research

### Frequency-aware analytics

Automatically adapt annualization factors and rolling window labels to the observation interval and trading calendar.

### Advanced volatility estimators

Implement Parkinson, Garman-Klass, Rogers-Satchell and Yang-Zhang estimators.

### EWMA and GARCH volatility

Introduce time-varying conditional volatility estimation.

### Rolling correlation

Investigate changes in cross-asset dependence over time.

### Dynamic conditional correlation

Implement DCC-GARCH or related multivariate volatility models.

### Data quality monitoring

Introduce outlier detection, quote freshness checks and systematic data validation.

### Option liquidity screening

Filter option chains using spreads, volume, open interest and quote availability.

### Market volatility surface calibration

Recover implied volatility from validated option prices and calibrate arbitrage-aware volatility models.

### Futures data infrastructure

Implement contract-specific histories and explicit rollover methodologies.

### Fixed income analytics

Distinguish yield changes from bond returns and introduce duration, convexity and yield curve analysis.

### Point-in-time research infrastructure

Preserve historical data availability and adjustment information for more rigorous backtesting.

These are proposed research extensions rather than currently implemented functionalities.

## 67. Academic and Technical References

- Campbell, J. Y., Lo, A. W. and MacKinlay, A. C. (1997). The Econometrics of Financial Markets. Princeton University Press.
- Tsay, R. S. (2010). Analysis of Financial Time Series. Wiley.
- Sharpe, W. F. (1966). Mutual Fund Performance. Journal of Business, 39(1), 119–138.
- Markowitz, H. (1952). Portfolio Selection. Journal of Finance, 7(1), 77–91.
- Hull, J. C. Options, Futures, and Other Derivatives.
- McNeil, A. J., Frey, R. and Embrechts, P. (2015). Quantitative Risk Management: Concepts, Techniques and Tools. Princeton University Press.
- Parkinson, M. (1980). The Extreme Value Method for Estimating the Variance of the Rate of Return. Journal of Business, 53(1), 61–65.
- pandas documentation: https://pandas.pydata.org/docs/
- NumPy documentation: https://numpy.org/doc/
- yfinance documentation: https://ranaroussi.github.io/yfinance/

---

CN Quant Lab — Quantitative Methodology Series

Chapter 10 / 11
