
# 08 — Portfolio Risk Management, Value at Risk and Expected Shortfall

## 1. Overview

The Portfolio Risk Management engine provides a quantitative framework for measuring potential portfolio losses under alternative market risk methodologies.

Source: `engines/risk/portfolio_risk.py`

The engine implements:

- Vectorized portfolio valuation.
- Aggregate portfolio Delta.
- Parametric Delta-Normal Value at Risk.
- Monte Carlo full-revaluation Value at Risk.
- Historical simulation Value at Risk.
- Analytical Expected Shortfall.
- Empirical Expected Shortfall with fractional tail weighting.
- Profit and loss distribution analysis.
- Synthetic historical return generation.
- Numerical and analytical validation.

The framework supports portfolios containing European calls, European puts and underlying asset positions.

Its objective is to compare linear risk approximations with nonlinear full-revaluation methodologies.

## 2. Market Risk

Market risk represents the possibility of financial losses resulting from changes in market variables.

Important market risk factors include:

- Equity prices.
- Foreign exchange rates.
- Interest rates.
- Credit spreads.
- Commodity prices.
- Implied volatility.
- Correlations.

The current engine primarily models underlying price risk.

Interest rates and implied volatility are held constant during individual risk simulations.

Consequently, the engine does not represent a complete multi-factor market risk framework.

## 3. Portfolio Representation

Each portfolio instrument is represented by:

```python
(instrument_type, strike, quantity)
```

For example:

```python
legs = [
    ("call", 90, 100),
    ("call", 110, -100)
]
```

This portfolio represents a bull call spread containing:

- 100 long lower-strike calls.
- 100 short higher-strike calls.

Signed quantities determine the direction and magnitude of each exposure.

The portfolio can contain calls, puts and underlying positions.

All instruments share the same underlying asset and common maturity and volatility assumptions.

## 4. Portfolio Valuation

The initial marked portfolio value is:

$$
V_0=\sum_{i=1}^{n}q_iV_i
$$

Where:

- q_i is the signed instrument quantity.
- V_i is the theoretical unit value.
- n is the number of portfolio instruments.

For European options:

$$
V_i=V_{BS}(S,K_i,T,r,\sigma)
$$

For underlying positions:

$$
V_i=S
$$

The future portfolio value under a market scenario is:

$$
V_h=
\sum_{i=1}^{n}
q_iV_i(S_h,T-h,r,\sigma)
$$

The portfolio is revalued using the shocked underlying price and reduced remaining maturity.

## 5. Vectorized Black-Scholes Pricing

The portfolio valuation function supports both scalar underlying prices and arrays of simulated prices.

```python
spot = np.asarray(S, dtype=float)

value = np.zeros_like(spot)
```

For positive remaining maturity, the engine calculates:

$$
d_1=
\frac{
\ln(S/K)+(r+\sigma^2/2)T
}{
\sigma\sqrt{T}
}
$$

$$
d_2=d_1-\sigma\sqrt{T}
$$

European call:

$$
C=SN(d_1)-Ke^{-rT}N(d_2)
$$

European put:

$$
P=Ke^{-rT}N(-d_2)-SN(-d_1)
$$

The NumPy and SciPy operations are applied simultaneously across arrays of scenario prices.

This avoids the need to execute a separate Python pricing loop for every simulated scenario.

The portfolio valuation engine nevertheless iterates over individual portfolio instruments.

## 6. Valuation at Expiration

When the remaining maturity is zero or negative, the function switches from Black-Scholes valuation to terminal payoff calculation.

For a call:

$$
C_T=\max(S_T-K,0)
$$

For a put:

$$
P_T=\max(K-S_T,0)
$$

The implementation uses:

```python
if T <= 0:

    if kind == "call":
        price = np.maximum(spot - K, 0)
    else:
        price = np.maximum(K - spot, 0)
```

This prevents division by zero in the Black-Scholes formula at expiration.

The risk simulation functions restrict the risk horizon so that it does not exceed the initial option maturity.

## 7. Profit and Loss Convention

The scenario PnL is defined as:

$$
\boxed{
PnL_h=V_h-V_0
}
$$

A positive PnL represents a gain.

A negative PnL represents a loss.

The corresponding loss variable is:

$$
\boxed{
L_h=-PnL_h
}
$$

The implementation explicitly converts PnL into losses:

```python
losses = -pnl
```

This convention ensures that adverse financial outcomes appear in the upper tail of the loss distribution.

The current risk engine measures changes in marked portfolio value.

It does not explicitly incorporate portfolio financing, transaction costs or additional cash flows during the risk horizon.

## 8. Value at Risk

Value at Risk measures a quantile of the portfolio loss distribution over a specified horizon.

For confidence level alpha:

$$
\boxed{
VaR_{\alpha}(L)
=
\inf\{l:\mathbb{P}(L\leq l)\geq\alpha\}
}
$$

For a continuous loss distribution:

$$
\mathbb{P}(L>VaR_{\alpha})=1-\alpha
$$

For example, a one-day 99% VaR of EUR 1 million means that, under the estimated model, the probability of losing more than EUR 1 million over one day is approximately 1%.

It does not mean that EUR 1 million is the maximum possible loss.

The actual loss beyond the VaR threshold may be substantially larger.

## 9. Confidence Levels

The confidence level determines which quantile of the loss distribution is measured.

| Confidence level | Tail probability | Expected exceedance frequency |
|---|---:|---|
| 95% | 5% | Approximately 1 in 20 |
| 97.5% | 2.5% | Approximately 1 in 40 |
| 99% | 1% | Approximately 1 in 100 |
| 99.9% | 0.1% | Approximately 1 in 1,000 |

These frequencies describe theoretical probabilities rather than guaranteed schedules of loss events.

The interpretation depends on model calibration, distribution assumptions and the selected risk horizon.

## 10. Expected Shortfall

Expected Shortfall measures the average loss in the worst portion of the loss distribution.

Its general quantile-based definition is:

$$
\boxed{
ES_{\alpha}(L)
=
\frac{1}{1-\alpha}
\int_{\alpha}^{1}
VaR_u(L)\,du
}
$$

For continuous distributions under suitable integrability conditions:

$$
ES_{\alpha}
=
\mathbb{E}
[L\mid L>VaR_{\alpha}]
$$

For distributions containing probability masses, the quantile-integral definition is more general than a simple conditional expectation above the VaR threshold.

Expected Shortfall captures information about the severity of tail losses that VaR does not provide.

## 11. VaR versus Expected Shortfall

Consider two portfolios with the same 99% VaR.

| Portfolio | 99% VaR | 99% Expected Shortfall |
|---|---:|---:|
| Portfolio A | EUR 1 million | EUR 1.2 million |
| Portfolio B | EUR 1 million | EUR 5 million |

Both portfolios have the same estimated 99th percentile loss.

However, Portfolio B has substantially more severe losses in the extreme tail.

Expected Shortfall reveals this difference.

VaR identifies a loss threshold.

Expected Shortfall measures the average severity of the worst tail outcomes.

## 12. Coherent Risk Measures

A coherent risk measure satisfies four principal properties.

### Monotonicity

If portfolio X always produces losses no greater than portfolio Y:

$$
L_X\leq L_Y
$$

Then:

$$
\rho(L_X)\leq\rho(L_Y)
$$

### Translation invariance

Adding a deterministic loss c increases risk by c:

$$
\rho(L+c)=\rho(L)+c
$$

### Positive homogeneity

For a positive scaling factor lambda:

$$
\rho(\lambda L)=\lambda\rho(L)
$$

### Subadditivity

Combining portfolios should not produce a risk measure greater than the sum of their individual risk measures:

$$
\rho(L_X+L_Y)
\leq
\rho(L_X)+\rho(L_Y)
$$

Expected Shortfall satisfies these properties for integrable losses under its standard definition.

Value at Risk is not generally subadditive.

This is one reason Expected Shortfall is important in modern portfolio risk management.

## 13. Aggregate Portfolio Delta

The engine calculates portfolio Delta as the sum of signed instrument sensitivities.

$$
\boxed{
\Delta_P=\sum_{i=1}^{n}q_i\Delta_i
}
$$

For underlying positions:

$$
\Delta_S=1
$$

For calls:

$$
\Delta_C=N(d_1)
$$

For puts:

$$
\Delta_P^{put}=N(d_1)-1
$$

The aggregate portfolio Delta measures the first-order sensitivity of portfolio value to changes in the underlying asset price.

The engine also reports Dollar Delta:

$$
\boxed{
DD=\Delta_PS
}
$$

Despite its conventional name, Dollar Delta is expressed in the monetary units of the underlying asset.

For a small proportional underlying return R:

$$
\Delta V\approx DD\times R
$$

## 14. Parametric Delta-Normal VaR

The parametric methodology approximates portfolio PnL using a first-order Taylor expansion:

$$
\Delta V\approx\Delta_P\Delta S
$$

Assume the underlying price change over a short horizon follows:

$$
\Delta S
\approx
S\sigma\sqrt{h}Z
$$

Where:

$$
Z\sim\mathcal{N}(0,1)
$$

The horizon h is expressed in years.

Consequently:

$$
PnL
\approx
\Delta_PS\sigma\sqrt{h}Z
$$

The approximate PnL distribution is normal with zero mean.

Its standard deviation is:

$$
\boxed{
\sigma_{PnL}
=
|\Delta_P|S\sigma\sqrt{h}
}
$$

The absolute Delta ensures that the standard deviation is non-negative.

## 15. Risk Horizon and Annualization

The engine converts the selected risk horizon into years using:

$$
h=\frac{H}{D}
$$

Where:

- H is the number of risk horizon days.
- D is the number of trading days per year.

The default annualization convention is:

$$
D=252
$$

Therefore:

$$
\sigma_h
=
\sigma_{\text{annual}}
\sqrt{\frac{H}{252}}
$$

For annualized volatility of 20%:

| Horizon | Approximate volatility |
|---|---:|
| 1 trading day | 1.26% |
| 5 trading days | 2.82% |
| 10 trading days | 3.98% |
| 21 trading days | 5.77% |
| 252 trading days | 20.00% |

Square-root-of-time scaling assumes variance accumulates proportionally with time.

This assumption may fail under serial dependence, changing volatility, jumps or other nonstationary market conditions.

## 16. Analytical Parametric VaR

Let:

$$
z_{\alpha}=\Phi^{-1}(\alpha)
$$

Where Phi is the standard normal cumulative distribution function.

Under the zero-mean normal approximation:

$$
\boxed{
VaR_{\alpha}
=
z_{\alpha}\sigma_{PnL}
}
$$

Substituting the portfolio PnL volatility:

$$
\boxed{
VaR_{\alpha}
=
\Phi^{-1}(\alpha)
|\Delta_P|S\sigma
\sqrt{\frac{H}{252}}
}
$$

The implementation calculates:

```python
pnl_std = (
    abs(delta)
    * S
    * sigma
    * np.sqrt(horizon)
)

z = norm.ppf(confidence)

var = z * pnl_std
```

The engine does not include expected return, Theta or nonlinear Gamma effects in this approximation.

## 17. Analytical Expected Shortfall

For a standard normal random variable Z:

$$
ES_{\alpha}(Z)
=
\frac{
\int_{z_{\alpha}}^{\infty}
z\phi(z)\,dz
}{
1-\alpha
}
$$

The standard normal density is:

$$
\phi(z)=
\frac{1}{\sqrt{2\pi}}
e^{-z^2/2}
$$

Its derivative satisfies:

$$
\phi'(z)=-z\phi(z)
$$

Therefore:

$$
\int_{z_{\alpha}}^{\infty}
z\phi(z)\,dz
=
\phi(z_{\alpha})
$$

For a zero-mean normal portfolio loss distribution:

$$
\boxed{
ES_{\alpha}
=
\sigma_{PnL}
\frac{\phi(z_{\alpha})}{1-\alpha}
}
$$

The implementation uses:

```python
expected_shortfall = (
    pnl_std
    * norm.pdf(z)
    / (1 - confidence)
)
```

This is the analytical Expected Shortfall formula under the engine's Delta-Normal assumptions.

## 18. Standard Normal Risk Multipliers

| Confidence | VaR multiplier | ES multiplier |
|---|---:|---:|
| 95% | 1.6449 | 2.0627 |
| 97.5% | 1.9600 | 2.3378 |
| 99% | 2.3263 | 2.6652 |
| 99.9% | 3.0902 | 3.3671 |

The multipliers are applied to the estimated portfolio PnL standard deviation.

Expected Shortfall exceeds VaR for a nondegenerate normal distribution.

## 19. Numerical Benchmark: Linear Equity Portfolio

Consider a portfolio containing 100 shares.

| Parameter | Value |
|---|---:|
| Number of shares | 100 |
| Share price | EUR 100 |
| Portfolio value | EUR 10,000 |
| Annualized volatility | 20% |
| Risk horizon | 1 trading day |
| Confidence level | 99% |
| Trading days per year | 252 |

Portfolio Delta:

$$
\Delta_P=100
$$

Dollar Delta:

$$
DD=100\times100=10,000
$$

Daily portfolio PnL volatility:

$$
\sigma_{PnL}
=
10,000
\times0.20
\times\sqrt{\frac{1}{252}}
$$

$$
\sigma_{PnL}\approx125.99
$$

The 99% parametric VaR is:

$$
VaR_{0.99}
=
2.326348\times125.988
$$

$$
\boxed{
VaR_{0.99}\approx293.09
}
$$

The corresponding Expected Shortfall is:

$$
ES_{0.99}
=
125.988\times2.665214
$$

$$
\boxed{
ES_{0.99}\approx335.79
}
$$

The estimated one-day 99% loss threshold is approximately EUR 293.

The average loss within the worst 1% of model outcomes is approximately EUR 336.

These results depend on the assumed normal distribution and constant volatility.

## 20. Limitations of Delta-Normal VaR

The first-order approximation ignores nonlinear option price behavior.

A second-order approximation would include Gamma:

$$
\Delta V
\approx
\Delta_P\Delta S
+
\frac{1}{2}\Gamma_P(\Delta S)^2
$$

A broader market risk approximation could include:

$$
\begin{aligned}
\Delta V\approx{}&
\Delta_P\Delta S\\
&+\frac{1}{2}\Gamma_P(\Delta S)^2\\
&+\nu_P\Delta\sigma\\
&+\Theta_P\Delta t\\
&+\rho_P\Delta r
\end{aligned}
$$

All sensitivities and factor changes must use consistent units.

The current parametric methodology retains only the Delta term.

A portfolio with approximately zero Delta may still have substantial Gamma, Vega and Theta exposure.

Therefore, a near-zero Delta-Normal VaR does not imply a risk-free derivatives portfolio.

## 21. Monte Carlo Full Revaluation

The Monte Carlo methodology generates alternative future underlying prices and revalues the entire portfolio under each scenario.

Unlike Delta-Normal VaR, the methodology does not rely on a linear approximation of option value.

For each simulated scenario j:

$$
PnL_j=
V(S_h^{(j)},T-h,r,\sigma)
-
V(S_0,T,r,\sigma)
$$

The resulting empirical PnL distribution is used to calculate VaR and Expected Shortfall.

The default simulation count is 50,000.

## 22. Physical versus Risk-Neutral Probability Measures

Risk management and derivative pricing have different probability-measure objectives.

### Physical measure

The physical probability measure P describes the assumed statistical behavior of market risk factors.

Under the physical measure:

$$
dS=\mu Sdt+\sigma SdW^P
$$

Where mu represents the assumed expected return.

### Risk-neutral measure

The risk-neutral probability measure Q is used for arbitrage-consistent derivative valuation.

For a non-dividend-paying asset:

$$
dS=rSdt+\sigma SdW^Q
$$

The Monte Carlo risk engine generates underlying scenarios using a configurable physical-measure drift.

It then uses risk-neutral Black-Scholes pricing to calculate the theoretical option value within each scenario.

This separation between scenario generation and derivative valuation is a central feature of quantitative market risk modelling.

## 23. Geometric Brownian Motion Scenario Generation

The physical-measure GBM process is:

$$
dS_t=\mu S_tdt+\sigma S_tdW_t^P
$$

Applying Ito's lemma to the logarithm of the asset price:

$$
d\ln S_t
=
\left(
\mu-\frac{\sigma^2}{2}
\right)dt
+
\sigma dW_t^P
$$

Integrating over the risk horizon:

$$
\ln\left(\frac{S_h}{S_0}\right)
=
\left(
\mu-\frac{\sigma^2}{2}
\right)h
+
\sigma\sqrt{h}Z
$$

Therefore:

$$
\boxed{
S_h=
S_0\exp\left[
\left(\mu-\frac{\sigma^2}{2}\right)h
+
\sigma\sqrt{h}Z
\right]
}
$$

The simulated underlying prices follow a lognormal distribution under the assumed model.

## 24. Distribution Properties

The expected future underlying price is:

$$
\mathbb{E}^{P}[S_h]
=
S_0e^{\mu h}
$$

Its variance is:

$$
\operatorname{Var}^{P}(S_h)
=
S_0^2e^{2\mu h}
\left(e^{\sigma^2h}-1\right)
$$

The default drift is:

$$
\mu=0
$$

Consequently:

$$
\mathbb{E}^{P}[S_h]=S_0
$$

A zero expected simple return does not imply zero expected logarithmic return.

The expected log return is:

$$
\mathbb{E}
\left[
\ln(S_h/S_0)
\right]
=
-\frac{\sigma^2}{2}h
$$

This distinction explains the volatility adjustment in the GBM exponent.

## 25. Monte Carlo Implementation

The scenario generation code is:

```python
rng = np.random.default_rng(seed)

Z = rng.standard_normal(n_simulations)

future_spots = S * np.exp(
    (mu - 0.5 * sigma**2) * horizon
    + sigma * np.sqrt(horizon) * Z
)
```

The initial portfolio is valued once:

```python
initial_value = portfolio_value(
    legs, S, T, r, sigma
)
```

The future portfolio is valued across all simulated underlying prices:

```python
future_values = portfolio_value(
    legs,
    future_spots,
    max(T - horizon, 0),
    r,
    sigma
)
```

The scenario PnL distribution is:

```python
pnl = future_values - initial_value
```

This procedure captures nonlinear option price responses to underlying movements.

## 26. Passage of Time

Unlike the Delta-Normal approximation, full revaluation incorporates the reduction in remaining option maturity.

$$
T_{\text{future}}=\max(T-h,0)
$$

Even when the underlying price remains unchanged, the option value may change because time has passed.

The resulting PnL therefore incorporates the effect of option time decay under the constant-rate and constant-volatility assumptions.

If the risk horizon reaches maturity, the portfolio valuation function switches to terminal option payoffs.

## 27. Nonlinear Risk Capture

Full revaluation captures the complete Black-Scholes price response to simulated underlying prices.

It therefore incorporates:

- Delta effects.
- Gamma effects.
- Higher-order spot sensitivities.
- The reduction in remaining maturity.
- Interactions between spot and remaining maturity.

However, it does not simulate changes in implied volatility or interest rates.

Consequently, full revaluation in this engine means full instrument repricing under the selected spot-and-time scenarios.

It does not mean that every relevant market risk factor is simulated.

## 28. Monte Carlo Tail Sampling

The number of observations in the extreme loss tail depends on the confidence level.

For N simulations:

$$
N_{\text{tail}}=N(1-\alpha)
$$

With 50,000 simulations:

| Confidence | Approximate tail observations |
|---|---:|
| 95% | 2,500 |
| 97.5% | 1,250 |
| 99% | 500 |
| 99.9% | 50 |

Higher confidence levels produce fewer observations in the relevant tail.

Consequently, extreme quantile and Expected Shortfall estimates may become less statistically stable.

Increasing the simulation count can reduce sampling uncertainty, but it does not eliminate model misspecification.

## 29. Monte Carlo Reproducibility

The engine uses NumPy's random number generator with an explicit seed.

The default seed is 42.

```python
rng = np.random.default_rng(seed)
```

Identical inputs and identical random generator settings allow reproducible numerical experiments.

Reproducibility supports:

- Regression testing.
- Model debugging.
- Controlled methodology comparisons.
- Research transparency.

A fixed seed does not guarantee that the resulting risk estimate is statistically representative.

Robust risk analysis should also examine sensitivity to alternative seeds and simulation counts.

## 30. Historical Simulation VaR

Historical simulation estimates portfolio risk by applying previously observed underlying returns to the current portfolio.

The methodology does not impose a normal distribution on the supplied historical returns.

For each historical scenario:

$$
S_h^{(j)}
=
S_0(1+R_h^{(j)})
$$

The portfolio is then fully revalued:

$$
PnL_j=
V(S_h^{(j)},T-h,r,\sigma)-V_0
$$

Historical simulation can preserve features of the supplied return sample such as:

- Asymmetry.
- Extreme returns.
- Non-normal empirical distributions.
- Historical volatility regimes.

However, its effectiveness depends on the relevance and quality of the historical sample.

## 31. Simple Returns and Logarithmic Returns

A simple daily return is:

$$
R_t=
\frac{S_t}{S_{t-1}}-1
$$

The corresponding logarithmic return is:

$$
\ell_t=\ln(1+R_t)
$$

Logarithmic returns are additive across consecutive periods:

$$
\ell_{t,h}
=
\sum_{j=0}^{H-1}\ell_{t-j}
$$

The equivalent compounded simple return is:

$$
R_{t,h}
=
e^{\ell_{t,h}}-1
$$

Equivalently:

$$
1+R_{t,h}
=
\prod_{j=0}^{H-1}(1+R_{t-j})
$$

The engine requires every supplied simple return to exceed -100%.

This ensures that logarithmic return conversion is mathematically defined.

## 32. Historical Horizon Aggregation

The historical risk engine constructs overlapping return windows.

The implementation is:

```python
log_returns = np.log1p(returns)

aggregated_returns = (
    pd.Series(log_returns)
    .rolling(horizon_days)
    .sum()
    .dropna()
    .to_numpy()
)
```

For N daily return observations and an H-day horizon, the number of overlapping scenarios is:

$$
N_{\text{scenarios}}=N-H+1
$$

For example, with 2,500 daily observations and a ten-day horizon:

$$
N_{\text{scenarios}}
=
2500-10+1
=
2491
$$

The resulting scenarios represent compounded ten-day historical returns.

Unlike the parametric methodology, historical simulation does not simply multiply one-day VaR by the square root of the risk horizon.

## 33. Numerical Return Aggregation Example

Consider three consecutive daily returns:

| Day | Simple return |
|---|---:|
| 1 | +2% |
| 2 | -3% |
| 3 | +1% |

The compounded return is:

$$
R_{3d}
=
1.02\times0.97\times1.01-1
$$

$$
R_{3d}=-0.000706
$$

Therefore:

$$
R_{3d}=-0.0706\%
$$

The arithmetic sum of the daily returns is zero.

However, the compounded return is negative.

The logarithmic aggregation methodology correctly captures this compounding effect.

## 34. Historical Scenario Construction

The future underlying prices are calculated using:

```python
future_spots = (
    S * np.exp(aggregated_returns)
)
```

Mathematically:

$$
S_h^{(j)}
=
S_0
\exp\left(
\sum_{t\in W_j}\ell_t
\right)
$$

Where W_j denotes a historical return window.

The historical return shock is applied to the current underlying price.

The historical portfolio itself is not reconstructed.

Instead, the current portfolio is exposed to historical underlying price movements.

## 35. Overlapping Window Dependence

Overlapping return windows increase the number of available historical scenarios.

However, adjacent windows share observations.

For example, two consecutive ten-day return windows share nine daily returns.

The resulting scenarios are therefore statistically dependent.

This dependence reduces the effective amount of independent information in the historical sample.

It is particularly important when evaluating:

- Confidence intervals.
- Extreme quantile stability.
- Statistical backtesting.
- Effective sample size.

The current engine does not explicitly adjust risk estimates for overlapping-window dependence.

## 36. Historical Tail Sample Size

With 2,491 overlapping historical scenarios:

| Confidence | Effective tail mass in observations |
|---|---:|
| 95% | 124.55 |
| 97.5% | 62.275 |
| 99% | 24.91 |
| 99.9% | 2.491 |

At the 99.9% confidence level, the Expected Shortfall estimate is determined by only a few of the worst historical observations.

This creates substantial statistical uncertainty.

The fractional weighting methodology handles non-integer tail sizes mathematically, but it cannot create additional independent tail information.

## 37. Empirical Value at Risk

The empirical risk statistics function first converts scenario PnL into losses.

```python
losses = -pnl
```

It then calculates the requested quantile:

```python
var = np.quantile(
    losses,
    confidence
)
```

The current implementation uses NumPy's default linear quantile interpolation convention.

Different statistical quantile conventions may produce slightly different empirical VaR estimates, especially for small samples.

The selected convention should remain consistent when comparing risk estimates.

## 38. Empirical Expected Shortfall

The engine implements Expected Shortfall through fractional weighting of the worst loss observations.

Let the loss observations be sorted in descending order:

$$
L_{(1)}
\geq
L_{(2)}
\geq
\cdots
\geq
L_{(N)}
$$

Define the desired tail mass:

$$
m=N(1-\alpha)
$$

Separate this quantity into integer and fractional components:

$$
k=\lfloor m\rfloor
$$

$$
\lambda=m-k
$$

The empirical Expected Shortfall is:

$$
\boxed{
ES_{\alpha}
=
\frac{
\sum_{i=1}^{k}L_{(i)}
+
\lambda L_{(k+1)}
}{
N(1-\alpha)
}
}
$$

The fractional term is omitted when lambda is zero.

This calculates the average loss over exactly the requested empirical tail probability.

## 39. Fractional Tail Weighting Example

Consider five loss observations sorted in descending order:

$$
[100,80,40,20,0]
$$

At confidence level 70%:

$$
m=5(1-0.70)=1.5
$$

Therefore:

$$
k=1
$$

$$
\lambda=0.5
$$

The worst 30% of the empirical distribution contains:

- The complete worst observation.
- Half of the second-worst observation.

The Expected Shortfall is:

$$
ES_{0.70}
=
\frac{100+0.5(80)}{1.5}
$$

$$
\boxed{
ES_{0.70}=93.3333
}
$$

A simple average of observations above an interpolated VaR threshold would not necessarily produce the same result.

Fractional weighting provides a precise representation of the desired empirical tail mass.

## 40. Expected Shortfall Implementation

The engine uses:

```python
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
```

When the desired tail mass is smaller than one observation, the formula returns the worst observed loss.

This is mathematically consistent with the empirical distribution but may be statistically unstable.

The implementation uses an interpolated empirical VaR and a fractional empirical tail-average ES.

These are distinct finite-sample estimation conventions.

## 41. Additional Risk Statistics

The empirical risk engine returns several complementary portfolio statistics.

### Mean PnL

$$
\overline{PnL}
=
\frac{1}{N}
\sum_{i=1}^{N}PnL_i
$$

### PnL volatility

$$
\sigma_{PnL}
=
\sqrt{
\frac{1}{N}
\sum_{i=1}^{N}
(PnL_i-\overline{PnL})^2
}
$$

The implementation uses NumPy's default population standard deviation convention, with ddof equal to zero.

### Worst PnL

$$
PnL_{\min}
=
\min_i PnL_i
$$

### Best PnL

$$
PnL_{\max}
=
\max_i PnL_i
$$

### Probability of loss

$$
\widehat{\mathbb{P}}(PnL<0)
=
\frac{1}{N}
\sum_{i=1}^{N}
\mathbf{1}_{\{PnL_i<0\}}
$$

Zero-PnL observations are not classified as losses.

These metrics provide additional information beyond VaR and Expected Shortfall.

## 42. Negative VaR and Expected Shortfall

The engine does not impose a zero floor on its risk estimates.

If the selected quantile of the loss distribution is negative, the reported VaR may also be negative.

A negative VaR indicates that the selected loss quantile corresponds to a gain under the estimated distribution.

Similarly, Expected Shortfall may be negative if even the selected worst tail contains gains on average.

This is a mathematical consequence of the signed loss convention.

It should not automatically be interpreted as a negative capital requirement or absence of financial risk.

## 43. Synthetic Historical Return Generation

The engine includes a synthetic return generator for development and testing.

```python
generate_synthetic_returns(
    n_days=2500,
    sigma=0.20,
    mu=0.0,
    seed=123,
    trading_days=252
)
```

Daily logarithmic returns are generated according to:

$$
\ell_t
=
\left(
\mu-\frac{\sigma^2}{2}
\right)\Delta t
+
\sigma\sqrt{\Delta t}Z_t
$$

Where:

$$
\Delta t=\frac{1}{252}
$$

The corresponding simple returns are:

$$
R_t=e^{\ell_t}-1
$$

The implementation uses:

```python
return np.expm1(log_returns)
```

Synthetic returns allow controlled and reproducible risk experiments.

They are not actual historical market observations.

Historical simulation performed using synthetic returns must be distinguished from historical simulation using observed financial market data.

## 44. Comparison of Risk Methodologies

| Characteristic | Delta-Normal | Monte Carlo | Historical |
|---|---|---|---|
| Approach | Analytical | Simulated scenarios | Historical scenarios |
| Portfolio valuation | Linear approximation | Full revaluation | Full revaluation |
| Gamma effects | No | Yes | Yes |
| Time decay | No | Yes | Yes |
| Spot distribution | Normal approximation | Lognormal GBM | Empirical returns |
| Volatility shocks | No | No | No |
| Interest rate shocks | No | No | No |
| Expected return | Zero | Configurable | Embedded in sample |
| VaR calculation | Analytical | Empirical quantile | Empirical quantile |
| Expected Shortfall | Analytical | Fractional tail average | Fractional tail average |
| Main advantage | Speed | Nonlinear flexibility | Historical distribution |
| Main limitation | Linearization | Model dependence | Historical sample dependence |

No methodology is universally superior.

The appropriate methodology depends on portfolio structure, available data, computational requirements and the intended risk management application.

## 45. Delta-Neutral Portfolio Example

Consider a portfolio with:

$$
\Delta_P=0
$$

The Delta-Normal approximation gives:

$$
\sigma_{PnL}=0
$$

Consequently:

$$
VaR_{\alpha}=0
$$

$$
ES_{\alpha}=0
$$

However, suppose the portfolio has significant Gamma exposure:

$$
\Gamma_P\neq0
$$

The second-order price response is:

$$
\Delta V
\approx
\frac{1}{2}
\Gamma_P(\Delta S)^2
$$

A short-Gamma portfolio may therefore experience substantial losses following large underlying movements despite having zero initial Delta.

Monte Carlo and historical full revaluation can capture this nonlinear spot exposure.

This example illustrates a fundamental limitation of first-order risk approximations.

## 46. Multi-Asset Risk and Correlation

A general multi-factor Delta-Normal framework would represent portfolio exposure using a sensitivity vector.

$$
\mathbf{d}
=
(d_1,d_2,\ldots,d_n)^\top
$$

Let the covariance matrix of risk factor changes be:

$$
\Sigma
$$

Portfolio PnL variance is then approximated by:

$$
\boxed{
\sigma_P^2
=
\mathbf{d}^{\top}
\Sigma
\mathbf{d}
}
$$

The corresponding VaR is:

$$
VaR_{\alpha}
=
z_{\alpha}
\sqrt{
\mathbf{d}^{\top}
\Sigma
\mathbf{d}
}
$$

The covariance matrix captures individual risk factor variances and cross-factor dependencies.

The current engine models a single underlying asset.

It does not implement covariance-based multi-asset VaR or correlated multi-factor Monte Carlo simulation.

## 47. Diversification and Concentration Risk

Diversification can reduce portfolio risk when underlying exposures are not perfectly positively correlated.

For two linear asset positions:

$$
\sigma_P^2
=
w_1^2\sigma_1^2
+
w_2^2\sigma_2^2
+
2w_1w_2\rho_{12}\sigma_1\sigma_2
$$

Where rho represents the correlation between asset returns.

However, correlations may change during periods of market stress.

Concentration in a single underlying asset can expose a portfolio to substantial idiosyncratic or market-specific losses.

The current engine aggregates multiple derivative positions on one underlying rather than modelling cross-asset diversification.

## 48. Marginal and Component VaR

In professional risk management, aggregate VaR may be decomposed into individual risk contributions.

For a differentiable and positively homogeneous risk measure:

$$
VaR_P
=
\sum_i
w_i
\frac{\partial VaR_P}{\partial w_i}
$$

Marginal VaR measures the sensitivity of total VaR to a small change in an individual position.

Component VaR measures the contribution of that position to aggregate VaR.

Incremental VaR measures the difference in portfolio risk before and after a proposed position change.

These methodologies are useful for risk budgeting and portfolio construction.

They are not currently implemented in CN Quant Lab.

## 49. VaR Backtesting

Risk model backtesting compares predicted VaR thresholds with subsequently realized losses.

Define an exception indicator:

$$
I_t=
\mathbf{1}_{\{L_t>VaR_{\alpha,t}\}}
$$

Under a correctly calibrated continuous model:

$$
\mathbb{E}[I_t]=1-\alpha
$$

For N observations, the expected number of exceptions is:

$$
\mathbb{E}[X]=N(1-\alpha)
$$

For a 99% daily VaR model and 250 trading observations:

$$
\mathbb{E}[X]=250(0.01)=2.5
$$

Observed exceptions may differ from this expectation because of sampling variability or model misspecification.

## 50. Kupiec Unconditional Coverage Test

The Kupiec test evaluates whether the observed VaR exception frequency is consistent with the target probability.

Define:

$$
p=1-\alpha
$$

$$
\widehat{p}=\frac{x}{N}
$$

Where x is the number of observed exceptions.

The likelihood-ratio statistic is:

$$
LR_{UC}
=
-2\ln
\left[
\frac{
(1-p)^{N-x}p^x
}{
(1-\widehat{p})^{N-x}
\widehat{p}^{x}
}
\right]
$$

Under suitable asymptotic assumptions:

$$
LR_{UC}\sim\chi_1^2
$$

The test evaluates unconditional exception frequency.

It does not independently establish that exceptions are serially independent.

The Kupiec test is presented as a future research extension and is not implemented in the current engine.

## 51. Christoffersen Independence Testing

A correctly calibrated conditional risk model should not systematically produce clustered VaR exceptions.

The Christoffersen framework evaluates exception independence and conditional coverage.

This can identify weaknesses that an unconditional exception-frequency test may overlook.

For example, a model may produce approximately the correct annual number of exceptions while failing to adapt to periods of rapidly increasing volatility.

The current engine does not implement formal VaR exception backtesting.

The separate trading strategy backtesting engine should not be confused with statistical market risk model backtesting.

## 52. Regulatory Context: Basel and FRTB

Expected Shortfall is an important measure in the Basel market risk framework.

The Fundamental Review of the Trading Book, commonly referred to as FRTB, introduced an Expected Shortfall-based internal models approach for market risk capital.

Important regulatory concepts include:

- 97.5% Expected Shortfall.
- Stressed risk calibration.
- Risk factor liquidity horizons.
- Modellable risk factors.
- Non-modellable risk factors.
- Trading desk-level model eligibility.
- PnL attribution.
- Regulatory backtesting.
- Capital aggregation requirements.

The framework is substantially more complex than calculating an ordinary portfolio Expected Shortfall.

CN Quant Lab illustrates foundational quantitative concepts relevant to this framework.

It does not implement the complete FRTB methodology and should not be described as a regulatory capital calculation engine.

## 53. Stress Testing versus VaR

VaR and Expected Shortfall depend on a specified probability distribution or empirical scenario sample.

Stress testing instead evaluates portfolio behavior under selected adverse market scenarios.

For example:

- A 30% equity market decline.
- A sudden increase in implied volatility.
- A large interest rate shock.
- A combined market crisis scenario.

Stress testing can reveal vulnerabilities that may not be sufficiently represented in the VaR distribution.

VaR, Expected Shortfall and stress testing should be interpreted as complementary risk management methodologies.

The separate CN Quant Lab stress testing engine provides deterministic multi-factor scenario analysis.

## 54. Python Implementation: Portfolio Valuation

Core function:

```python
portfolio_value(
    legs,
    S,
    T,
    r,
    sigma
)
```

The function accepts scalar or array-like underlying prices.

It returns a Python float for scalar portfolio valuations.

For vectorized scenario valuations, it returns a NumPy array.

The function supports terminal payoff evaluation when remaining maturity is non-positive.

## 55. Python Implementation: Parametric VaR

Core function:

```python
parametric_var(
    legs,
    S=100,
    T=1,
    r=0.05,
    sigma=0.20,
    horizon_days=1,
    confidence=0.99,
    trading_days=252
)
```

The function returns:

```python
{
    "VaR": float(var),
    "Expected Shortfall": float(expected_shortfall),
    "Portfolio Delta": float(delta),
    "Dollar Delta": float(delta * S),
    "PnL Volatility": float(pnl_std)
}
```

The methodology calculates analytical risk measures without generating individual scenarios.

## 56. Python Implementation: Monte Carlo VaR

Core function:

```python
monte_carlo_var(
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
)
```

The calculation sequence is:

1. Validate market parameters.
2. Validate the simulation count.
3. Convert the risk horizon into years.
4. Verify that the horizon does not exceed maturity.
5. Initialize the random number generator.
6. Generate standard normal random variables.
7. Generate future underlying prices.
8. Calculate the initial portfolio value.
9. Revalue the portfolio across simulated scenarios.
10. Calculate scenario PnL.
11. Calculate empirical risk statistics.
12. Return the complete simulation output.

## 57. Python Implementation: Historical VaR

Core function:

```python
historical_var(
    legs,
    historical_returns,
    S=100,
    T=1,
    r=0.05,
    sigma=0.20,
    horizon_days=1,
    confidence=0.99,
    trading_days=252
)
```

The calculation sequence is:

1. Validate market parameters.
2. Validate the integer risk horizon.
3. Convert historical returns into a NumPy array.
4. Reject non-finite returns.
5. Reject returns at or below -100%.
6. Verify that sufficient historical data is available.
7. Convert simple returns into logarithmic returns.
8. Construct overlapping horizon returns.
9. Apply historical shocks to the current spot price.
10. Calculate the initial portfolio value.
11. Revalue the portfolio across historical scenarios.
12. Calculate scenario PnL.
13. Calculate empirical risk statistics.
14. Return the complete historical simulation output.

## 58. Empirical Risk Output Structure

The Monte Carlo and historical simulation functions return:

```python
{
    "statistics": statistics,
    "pnl": pnl,
    "future_spots": future_spots,
    "initial_value": initial_value
}
```

The statistics dictionary contains:

| Field | Description |
|---|---|
| VaR | Empirical loss quantile |
| Expected Shortfall | Fractionally weighted tail loss |
| Mean PnL | Average scenario PnL |
| PnL Volatility | Population standard deviation |
| Worst PnL | Minimum scenario PnL |
| Best PnL | Maximum scenario PnL |
| Probability of Loss | Fraction of negative PnL scenarios |
| Observations | Number of PnL observations |

The full scenario arrays allow further distribution analysis and visualization.

## 59. Computational Complexity

Let:

- L denote the number of portfolio instruments.
- N denote the number of Monte Carlo scenarios.
- M denote the number of historical scenarios.

Parametric Delta-Normal risk calculation requires approximately:

$$
O(L)
$$

Monte Carlo full revaluation requires approximately:

$$
O(LN)
$$

Historical full revaluation requires approximately:

$$
O(LM)
$$

Empirical Expected Shortfall additionally requires sorting the scenario losses.

The sorting complexity is approximately:

$$
O(N\log N)
$$

For Monte Carlo risk, the overall computational complexity is therefore approximately:

$$
O(LN+N\log N)
$$

The corresponding historical complexity is:

$$
O(LM+M\log M)
$$

Vectorized scenario valuation reduces Python-level iteration overhead.

## 60. Numerical Validation

The standalone validation compares three risk methodologies using a bull call spread.

The tested confidence levels are:

- 95%.
- 99%.
- 99.9%.

The risk horizon is ten trading days.

The validation checks that Expected Shortfall is not below VaR for the tested configurations:

```python
assert (
    result["Expected Shortfall"]
    >= result["VaR"] - 1e-8
)
```

The historical comparison uses synthetic returns generated for development and testing.

This is a controlled methodology comparison rather than empirical validation against realized market losses.

## 61. Vectorized Pricing Validation

The vectorized portfolio valuation function is compared against the original scalar Black-Scholes pricing engine.

```python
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
```

The test is performed for both European calls and puts.

The assertion checks numerical consistency between the two pricing implementations.

NumPy's default relative tolerance also applies because rtol is not explicitly specified.

This should not be described as a strictly absolute error tolerance of 1e-10.

## 62. Linear Portfolio Validation

The engine validates its analytical Delta-Normal VaR against a known linear portfolio formula.

```python
stock = [("stock", 100, 100)]

linear_risk = parametric_var(
    stock,
    confidence=0.99,
    horizon_days=1
)
```

The theoretical benchmark is:

```python
theoretical_var = (
    100 * 100 * 0.20
    / np.sqrt(252)
    * norm.ppf(0.99)
)
```

The validation requires:

```python
assert np.isclose(
    linear_risk["VaR"],
    theoretical_var
)
```

This confirms consistency with the analytical normal-distribution risk formula.

## 63. Monte Carlo Reproducibility Validation

The standalone demonstration performs two Monte Carlo simulations using the same random seed.

```python
mc1 = monte_carlo_var(stock, seed=42)
mc2 = monte_carlo_var(stock, seed=42)
```

The resulting PnL arrays are compared:

```python
assert np.array_equal(
    mc1["pnl"],
    mc2["pnl"]
)
```

This verifies exact reproducibility within the tested execution environment.

It does not establish that the simulated distribution accurately represents future market behavior.

## 64. Model Risk

Model risk arises when financial decisions rely on inaccurate or incomplete model assumptions.

Potential sources of model risk include:

- Incorrect volatility estimates.
- Inappropriate probability distributions.
- Insufficient historical data.
- Incorrect market risk factor selection.
- Unstable correlations.
- Numerical errors.
- Incorrect instrument representation.
- Inadequate tail modelling.
- Market regime changes.
- Inconsistent valuation assumptions.

The engine's numerical validation addresses selected implementation risks.

It does not eliminate statistical estimation risk or economic model risk.

## 65. Current Model Limitations

The current implementation assumes:

- A single underlying asset.
- European-style options.
- A common option maturity.
- Constant interest rates.
- Constant implied volatility.
- No dividend payments.
- No transaction costs.
- No explicit funding costs.
- No market liquidity constraints.
- No margin requirements.
- No credit risk factors.
- No correlated multi-asset risk factors.

Additional methodological limitations include:

- Delta-Normal VaR ignores nonlinear exposures.
- Monte Carlo scenarios follow constant-volatility GBM.
- Monte Carlo scenario volatility and option pricing volatility use the same input.
- Historical scenarios use overlapping return windows.
- Historical simulation depends on the selected return sample.
- Extreme confidence levels may have insufficient tail observations.
- Formal VaR backtesting is not implemented.
- Confidence intervals for VaR and Expected Shortfall are not returned.
- Comprehensive input validation is not implemented in every helper function.
- The engine does not implement regulatory capital requirements.

The model is designed for educational quantitative research and controlled portfolio risk analysis.

## 66. Further Research

### Delta-Gamma VaR

Introduce second-order spot sensitivities into analytical risk approximations.

### Multi-factor Monte Carlo

Simulate multiple correlated market risk factors.

### Separate physical and implied volatility

Distinguish scenario-generation volatility from derivative valuation volatility.

### Student-t distributions

Investigate heavy-tailed market return assumptions.

### Filtered historical simulation

Adjust historical return shocks for changes in conditional volatility.

### EWMA volatility

Introduce exponentially weighted volatility estimation.

### GARCH models

Model time-varying conditional volatility and volatility clustering.

### Extreme Value Theory

Investigate statistical models specifically designed for extreme tail observations.

### Importance sampling

Improve the efficiency of rare-event Monte Carlo estimation.

### Risk contribution analysis

Implement marginal, component and incremental risk measures.

### Statistical backtesting

Implement Kupiec and Christoffersen tests and additional Expected Shortfall validation methodologies.

### Regulatory research

Extend the framework toward liquidity horizon adjustments and stressed Expected Shortfall.

These are proposed research extensions rather than currently implemented functionalities.

## 67. Academic References

- Artzner, P., Delbaen, F., Eber, J. M. and Heath, D. (1999). Coherent Measures of Risk. Mathematical Finance, 9(3), 203–228.
- Acerbi, C. and Tasche, D. (2002). On the Coherence of Expected Shortfall. Journal of Banking and Finance, 26(7), 1487–1503.
- Jorion, P. (2007). Value at Risk: The New Benchmark for Managing Financial Risk. McGraw-Hill.
- McNeil, A. J., Frey, R. and Embrechts, P. (2015). Quantitative Risk Management: Concepts, Techniques and Tools. Princeton University Press.
- Glasserman, P. (2004). Monte Carlo Methods in Financial Engineering. Springer.
- Kupiec, P. H. (1995). Techniques for Verifying the Accuracy of Risk Measurement Models. Journal of Derivatives, 3(2), 73–84.
- Christoffersen, P. F. (1998). Evaluating Interval Forecasts. International Economic Review, 39(4), 841–862.
- Basel Committee on Banking Supervision (2019). Minimum Capital Requirements for Market Risk. Bank for International Settlements.
- Hull, J. C. Risk Management and Financial Institutions.

---

CN Quant Lab — Quantitative Methodology Series

Chapter 08 / 11
