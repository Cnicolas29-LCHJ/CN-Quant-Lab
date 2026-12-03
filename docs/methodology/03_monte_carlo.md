
# 03 — Monte Carlo Pricing and Stochastic Simulation

## 1. Overview

The Monte Carlo engine provides numerical valuation of European options and stochastic simulation of underlying asset price trajectories.

Source: `engines/pricing/monte_carlo.py`

The engine contains two principal functions:

- `monte_carlo_price`: terminal-payoff simulation and statistical option valuation.
- `simulate_paths`: simulation of complete underlying price trajectories.

The first function estimates theoretical option premiums, while the second provides simulated trajectories for visualization and dynamic hedging analysis.

## 2. Theoretical Foundation

Monte Carlo methods approximate mathematical expectations through repeated random sampling.

Under the risk-neutral probability measure, a derivative with terminal payoff Phi has theoretical value:

$$
V_0=e^{-rT}\mathbb{E}^{Q}[\Phi(S_T)]
$$

Instead of solving this expectation analytically, Monte Carlo simulation approximates it using a finite sample of possible terminal asset prices.

The method is particularly useful when analytical pricing formulas are unavailable.

## 3. Model Assumptions

The current implementation assumes:

- Geometric Brownian Motion.
- Constant annualized volatility.
- Constant risk-free interest rate.
- No dividend payments.
- Lognormally distributed asset prices.
- Independent Brownian increments.
- European-style terminal payoffs.
- Risk-neutral valuation.
- No transaction costs in the pricing engine.

These assumptions are consistent with the Black-Scholes pricing framework.

## 4. Geometric Brownian Motion

Under the risk-neutral measure:

$$
dS_t=rS_tdt+\sigma S_tdW_t^Q
$$

Where:

- S is the underlying asset price.
- r is the risk-free interest rate.
- sigma is annualized volatility.
- W is a standard Brownian motion under Q.

The stochastic differential equation contains two components:

$$
rS_tdt
$$

The deterministic risk-neutral drift.

$$
\sigma S_tdW_t^Q
$$

The stochastic diffusion component.

## 5. Derivation of the Exact Solution

Define:

$$
X_t=\ln(S_t)
$$

Applying Ito's lemma:

$$
dX_t=
\frac{1}{S_t}dS_t
-\frac{1}{2S_t^2}(dS_t)^2
$$

Using the quadratic variation of Brownian motion:

$$
(dW_t)^2=dt
$$

We obtain:

$$
dX_t=
\left(r-\frac{\sigma^2}{2}\right)dt
+\sigma dW_t^Q
$$

Integrating between time zero and maturity:

$$
\ln(S_T)-\ln(S_0)=
\left(r-\frac{\sigma^2}{2}\right)T
+\sigma W_T^Q
$$

Since:

$$
W_T^Q=\sqrt{T}Z
$$

Where Z follows a standard normal distribution, the exact terminal solution is:

$$
\boxed{
S_T=S_0\exp\left[
\left(r-\frac{\sigma^2}{2}\right)T
+\sigma\sqrt{T}Z
\right]
}
$$

The negative half-variance term is the Ito correction.

It ensures consistency between the logarithmic drift and the expected asset price.

## 6. Distributional Properties

The logarithmic terminal return follows:

$$
\ln\left(\frac{S_T}{S_0}\right)
\sim
\mathcal{N}
\left(
\left(r-\frac{\sigma^2}{2}\right)T,
\sigma^2T
\right)
$$

Consequently, terminal asset prices are lognormally distributed.

The expected terminal price is:

$$
\mathbb{E}^{Q}[S_T]=S_0e^{rT}
$$

The variance is:

$$
\operatorname{Var}^{Q}(S_T)
=
S_0^2e^{2rT}
\left(e^{\sigma^2T}-1\right)
$$

The discounted underlying price satisfies:

$$
\mathbb{E}^{Q}[e^{-rT}S_T]=S_0
$$

This martingale relationship is an important consistency property of risk-neutral simulation.

## 7. Monte Carlo Option Valuation

Generate N independent standard normal random variables:

$$
Z_1,Z_2,\ldots,Z_N
\sim\mathcal{N}(0,1)
$$

For each random draw, calculate:

$$
S_T^{(i)}=
S_0\exp\left[
\left(r-\frac{\sigma^2}{2}\right)T
+\sigma\sqrt{T}Z_i
\right]
$$

### European call payoff

$$
\Phi_C(S_T^{(i)})
=
\max(S_T^{(i)}-K,0)
$$

### European put payoff

$$
\Phi_P(S_T^{(i)})
=
\max(K-S_T^{(i)},0)
$$

Discount each simulated payoff:

$$
Y_i=e^{-rT}\Phi(S_T^{(i)})
$$

The Monte Carlo price estimator is:

$$
\boxed{
\widehat{V}_N=
\frac{1}{N}\sum_{i=1}^{N}Y_i
}
$$

The current engine samples terminal prices directly rather than generating unnecessary intermediate time steps for European vanilla option pricing.

Under the stated assumptions, the terminal sampling method introduces no time-discretization bias.

## 8. Law of Large Numbers

The law of large numbers establishes that:

$$
\widehat{V}_N
\xrightarrow[]{a.s.}
\mathbb{E}^{Q}[Y]
$$

As the number of independent simulations increases, the estimated option price converges almost surely to its theoretical value.

However, increasing the simulation count does not guarantee that every individual estimate becomes closer to the analytical benchmark.

Convergence is statistical rather than monotonic.

## 9. Central Limit Theorem

For independent and identically distributed discounted payoffs with finite variance:

$$
\sqrt{N}
\left(
\widehat{V}_N-V
\right)
\xrightarrow[]{d}
\mathcal{N}(0,\sigma_Y^2)
$$

Where:

$$
\sigma_Y^2=\operatorname{Var}(Y)
$$

The central limit theorem provides the statistical foundation for the standard error and confidence interval calculated by the engine.

## 10. Standard Error

The sample variance of discounted payoffs is:

$$
s_Y^2=
\frac{1}{N-1}
\sum_{i=1}^{N}
(Y_i-\widehat{V}_N)^2
$$

The estimated standard error is:

$$
\boxed{
SE=\frac{s_Y}{\sqrt{N}}
}
$$

The implementation uses:

```python
standard_error = (
    np.std(discounted, ddof=1)
    / np.sqrt(n_simulations)
)
```

The argument `ddof=1` applies the sample variance correction.

Standard error measures the statistical uncertainty of the estimated option premium.

It must not be confused with the volatility of the underlying asset or the standard deviation of individual option payoffs.

## 11. Confidence Intervals

The engine constructs an approximate 95% confidence interval:

$$
CI_{95\%}=
\left[
\widehat{V}_N-1.96SE,
\widehat{V}_N+1.96SE
\right]
$$

Under suitable large-sample conditions, approximately 95% of confidence intervals constructed from repeated independent simulations would contain the true theoretical price.

This does not mean that the true price has a 95% probability of belonging to a particular realized interval.

The confidence interval measures sampling uncertainty under the assumed model.

It does not measure model risk.

For small samples or highly asymmetric rare-event payoffs, the normal approximation may be unreliable.

## 12. Convergence Rate

The standard Monte Carlo convergence rate is:

$$
SE=O(N^{-1/2})
$$

Consequently:

- Multiplying the simulation count by 4 approximately halves the standard error.
- Multiplying the simulation count by 100 approximately divides the standard error by 10.

Illustrative convergence:

| Simulations | Relative Standard Error |
|---:|---:|
| 1,000 | 100% |
| 10,000 | 31.62% |
| 100,000 | 10% |
| 1,000,000 | 3.16% |

The values are relative to the theoretical standard error at 1,000 simulations, assuming a fixed payoff variance.

This relatively slow convergence motivates variance reduction techniques.

## 13. Random Number Generation

The implementation uses NumPy's modern random number generator:

```python
rng = np.random.default_rng(seed)
Z = rng.standard_normal(n_simulations)
```

The default seed is 42.

A fixed seed allows reproducible numerical experiments under a consistent software environment.

Changing the seed produces a different pseudo-random sample.

Reproducibility is useful for:

- Automated testing.
- Model comparison.
- Debugging.
- Numerical research.
- Controlled sensitivity analysis.

A fixed seed does not eliminate sampling uncertainty.

## 14. Complete Asset Price Path Simulation

The second function simulates the evolution of the underlying asset across a time grid.

Divide the maturity into M intervals:

$$
\Delta t=\frac{T}{M}
$$

The exact GBM transition is:

$$
S_{j+1}
=
S_j\exp\left[
\left(r-\frac{\sigma^2}{2}\right)\Delta t
+\sigma\sqrt{\Delta t}Z_j
\right]
$$

The normal random variables are independent across time steps and simulated paths.

Define the logarithmic increments:

$$
X_j=
\left(r-\frac{\sigma^2}{2}\right)\Delta t
+\sigma\sqrt{\Delta t}Z_j
$$

The simulated asset price is:

$$
S_j=S_0\exp\left(
\sum_{k=1}^{j}X_k
\right)
$$

The implementation calculates these cumulative logarithmic increments using NumPy vectorization.

```python
log_paths = np.cumsum(
    increments, axis=0
)

paths = S * np.exp(log_paths)
```

The initial asset price is inserted as the first observation of every trajectory.

The method uses exact GBM transitions at the selected observation dates rather than an Euler approximation.

Continuous behavior between observation dates is not explicitly simulated.

## 15. Path Matrix Structure

The random number matrix has dimensions:

$$
M\times P
$$

Where:

- M is the number of time steps.
- P is the number of simulated paths.

After adding the initial observation, the asset price matrix has dimensions:

$$
(M+1)\times P
$$

The default path simulation parameters are:

| Parameter | Default |
|---|---:|
| Number of paths | 100 |
| Number of time steps | 252 |
| Random seed | 42 |

With these defaults, the resulting matrix contains 253 observations for each of the 100 paths.

The associated time vector contains 253 equally spaced observations from zero to maturity.

## 16. Python Implementation

### Pricing function

```python
monte_carlo_price(
    S, K, T, r, sigma,
    option_type="call",
    n_simulations=100_000,
    seed=42
)
```

The function performs the following operations:

1. Validate market parameters.
2. Validate the simulation count.
3. Validate the option type.
4. Initialize the random number generator.
5. Generate standard normal random variables.
6. Simulate terminal underlying prices.
7. Calculate option payoffs.
8. Discount the payoffs.
9. Estimate the theoretical option premium.
10. Calculate standard error.
11. Construct the confidence interval.
12. Return numerical results and simulation arrays.

The returned dictionary contains:

```python
{
    "price": price,
    "standard_error": standard_error,
    "ci_lower": ci_lower,
    "ci_upper": ci_upper,
    "terminal_prices": ST,
    "discounted_payoffs": discounted
}
```

### Path simulation function

```python
simulate_paths(
    S, T, r, sigma,
    n_paths=100,
    n_steps=252,
    seed=42
)
```

The function returns:

```python
return time, paths
```

The pricing function explicitly rejects non-positive spot, strike, maturity and volatility, fewer than two simulations and unsupported option types.

The path simulation function does not currently implement equivalent explicit parameter validation.

## 17. Numerical Benchmark

Reference market parameters:

| Parameter | Value |
|---|---:|
| Spot price | 100 |
| Strike price | 100 |
| Maturity | 1 year |
| Risk-free rate | 5% |
| Volatility | 20% |
| Simulations | 100,000 |
| Random seed | 42 |

Black-Scholes analytical benchmark:

| Instrument | Theoretical Price |
|---|---:|
| European call | 10.450584 |
| European put | 5.573526 |

The standalone demonstration compares the Monte Carlo estimates against these analytical prices.

It reports:

- Monte Carlo estimated premium.
- Black-Scholes theoretical premium.
- Absolute pricing error.
- Estimated standard error.
- Approximate 95% confidence interval.
- Whether the analytical benchmark belongs to that interval.

The benchmark may fall outside the confidence interval in a statistically valid simulation.

A single confidence interval is not sufficient to establish model correctness.

## 18. Numerical Validation

The Monte Carlo engine can be validated through:

- Comparison with analytical Black-Scholes prices.
- Reproducibility under a fixed random seed.
- Verification of terminal price moments.
- Verification of the discounted asset martingale property.
- Positive simulated asset prices.
- Correct path matrix dimensions.
- Correct initial asset prices.
- Statistical convergence analysis.
- Input validation checks for the pricing function.

Automated tests provide numerical consistency checks and regression protection.

They do not eliminate model risk or establish production readiness.

## 19. Computational Complexity

For terminal-payoff pricing with N simulations:

$$
\text{Time complexity}=O(N)
$$

$$
\text{Memory complexity}=O(N)
$$

For complete path simulation with M time steps and P paths:

$$
\text{Time complexity}=O(MP)
$$

$$
\text{Memory complexity}=O(MP)
$$

The current implementation uses vectorized NumPy operations rather than explicit Python loops over individual paths.

Vectorization improves computational efficiency, although large simulation matrices can consume substantial memory.

## 20. Trading and Structuring Applications

Monte Carlo methods provide a foundation for:

- Derivatives valuation.
- Structured product pricing.
- Path-dependent payoff analysis.
- Dynamic hedging simulation.
- Exposure analysis.
- Scenario generation.
- Numerical model benchmarking.

Potential applications include Asian options, basket options, barrier options and autocallable products.

These exotic products are not currently implemented by the pricing function.

They would require additional payoff definitions and, in some cases, more advanced simulation techniques.

For example, continuously monitored barrier options may require Brownian bridge corrections to account for barrier crossings between observation dates.

## 21. Model Limitations

The current implementation does not explicitly incorporate:

- Stochastic volatility.
- Price jumps.
- Stochastic interest rates.
- Dividend payments.
- Correlated multi-asset processes.
- Variance reduction techniques.
- Quasi-Monte Carlo sampling.
- Early exercise.
- Exotic option payoff functions.
- Market liquidity constraints.

The simulation produces risk-neutral scenarios for valuation purposes.

These scenarios should not be interpreted as real-world forecasts of future market prices.

The normal confidence interval can be unreliable for rare-event payoffs or insufficient sample sizes.

The pricing function and path simulation function also differ in their explicit input-validation behavior.

## 22. Further Research

Potential extensions include:

### Antithetic variates

Use paired random draws Z and -Z to reduce estimator variance when the payoff relationship is suitable.

### Control variates

Use a correlated variable with a known expectation to improve statistical efficiency.

### Importance sampling

Modify the sampling distribution and apply likelihood weights to improve rare-event estimation.

### Quasi-Monte Carlo

Use low-discrepancy sequences such as Sobol sequences.

### Longstaff-Schwartz

Use least-squares regression to approximate optimal early exercise decisions for American-style derivatives.

### Advanced stochastic models

- Heston stochastic volatility.
- Merton jump-diffusion.
- Multi-asset correlated GBM.
- Local volatility models.
- Stochastic interest rate models.

These extensions represent future research opportunities rather than current engine functionality.

## 23. Academic References

- Glasserman, P. (2004). Monte Carlo Methods in Financial Engineering. Springer.
- Shreve, S. E. (2004). Stochastic Calculus for Finance II: Continuous-Time Models. Springer.
- Hull, J. C. Options, Futures, and Other Derivatives.
- Longstaff, F. A. and Schwartz, E. S. (2001). Valuing American Options by Simulation: A Simple Least-Squares Approach. Review of Financial Studies, 14(1), 113–147.

---

CN Quant Lab — Quantitative Methodology Series

Chapter 03 / 11

