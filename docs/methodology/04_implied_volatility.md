
# 04 — Implied Volatility and Numerical Root Finding

## 1. Overview

The implied volatility engine extracts the volatility parameter consistent with an observed European option premium under the Black-Scholes pricing framework.

Source: `engines/pricing/implied_volatility.py`

The engine combines:

- Analytical Black-Scholes valuation.
- No-arbitrage price validation.
- Numerical root finding.
- Brent's algorithm.
- Volatility recovery tests.

It provides the numerical foundation for implied volatility analysis and volatility surface construction within CN Quant Lab.

## 2. Definition of Implied Volatility

Implied volatility is the volatility parameter that makes a theoretical option price equal to its observed market price.

$$
V_{BS}(S,K,T,r,\sigma_{\text{imp}})
=
V_{\text{market}}
$$

Unlike historical volatility, implied volatility is extracted from option prices.

It reflects market pricing of uncertainty and incorporates risk premia, supply and demand, and model assumptions.

It should not be interpreted as an unbiased forecast of future realized volatility.

## 3. Historical, Realized and Implied Volatility

| Volatility | Definition | Data source |
|---|---|---|
| Historical | Estimate of past return variability | Historical asset prices |
| Realized | Variability measured over an observed period | Observed asset returns |
| Implied | Volatility consistent with an option premium | Option market prices |

Historical volatility is commonly estimated using logarithmic returns:

$$
R_t=\ln\left(\frac{S_t}{S_{t-1}}\right)
$$

An annualized historical volatility estimator is:

$$
\sigma_{\text{hist}}=
\sqrt{252}\operatorname{Std}(R_t)
$$

The annualization factor assumes 252 trading observations per year.

Realized variance can also be estimated from squared returns:

$$
RV=\sum_{i=1}^{n}R_i^2
$$

The corresponding realized volatility over the observation period is:

$$
\sigma_{\text{realized}}=\sqrt{RV}
$$

Historical and realized volatility are closely related concepts, but their precise estimation conventions may differ.

Implied volatility is instead obtained by solving an inverse pricing problem.

## 4. The Inverse Black-Scholes Problem

The standard Black-Scholes call pricing formula is:

$$
C=SN(d_1)-Ke^{-rT}N(d_2)
$$

Where:

$$
d_1=
\frac{\ln(S/K)+(r+\sigma^2/2)T}
{\sigma\sqrt{T}}
$$

$$
d_2=d_1-\sigma\sqrt{T}
$$

The direct pricing problem calculates an option premium from a known volatility.

The inverse pricing problem calculates volatility from a known option premium.

Define the objective function:

$$
f(\sigma)=V_{BS}(\sigma)-V_{\text{market}}
$$

The objective is to find:

$$
\boxed{f(\sigma_{\text{imp}})=0}
$$

There is no general elementary closed-form expression for implied volatility.

A numerical root-finding algorithm is therefore required.

## 5. Existence and Uniqueness

The sensitivity of a European option price to volatility is given by Vega:

$$
\frac{\partial V}{\partial\sigma}
=
S\phi(d_1)\sqrt{T}
$$

For positive spot, strike, maturity and volatility:

$$
S>0,\quad K>0,\quad T>0,\quad \sigma>0
$$

The standard normal density satisfies:

$$
\phi(d_1)>0
$$

Consequently:

$$
\frac{\partial V}{\partial\sigma}>0
$$

The Black-Scholes option price is therefore strictly increasing with volatility.

The objective function is also continuous and strictly increasing.

If the observed market price lies strictly between the limiting option prices, the intermediate value theorem guarantees the existence of a positive finite implied volatility.

Strict monotonicity guarantees uniqueness.

This theoretical result applies to both European calls and puts under the current model assumptions.

## 6. No-Arbitrage Pricing Bounds

Define the discounted strike:

$$
D_K=Ke^{-rT}
$$

For a non-dividend-paying underlying, European call prices satisfy:

$$
\max(S-D_K,0)\leq C\leq S
$$

European put prices satisfy:

$$
\max(D_K-S,0)\leq P\leq D_K
$$

The engine requires strict inequalities because it searches for strictly positive finite implied volatility.

### European call

$$
\max(S-Ke^{-rT},0)<C_{\text{market}}<S
$$

### European put

$$
\max(Ke^{-rT}-S,0)<P_{\text{market}}<Ke^{-rT}
$$

These bounds are necessary for the current Black-Scholes inversion.

They do not establish that an entire option chain or volatility surface is arbitrage-free.

## 7. Limiting Option Prices

As volatility approaches zero:

$$
\lim_{\sigma\to0^+}C
=
\max(S-Ke^{-rT},0)
$$

$$
\lim_{\sigma\to0^+}P
=
\max(Ke^{-rT}-S,0)
$$

As volatility approaches infinity:

$$
\lim_{\sigma\to\infty}C=S
$$

$$
\lim_{\sigma\to\infty}P=Ke^{-rT}
$$

These limiting relationships explain the strict pricing bounds used by the engine.

An option price equal to a limiting bound does not correspond to a strictly positive finite implied volatility.

## 8. Numerical Root Finding

Several numerical methods can solve the implied volatility problem.

### Bisection Method

Assume a continuous function satisfies:

$$
f(a)f(b)<0
$$

A root exists inside the interval.

Calculate the midpoint:

$$
c=\frac{a+b}{2}
$$

Retain the subinterval containing the sign change.

Repeat until the interval is sufficiently small.

After n iterations, the interval width is:

$$
\frac{b-a}{2^n}
$$

Bisection is robust but may converge relatively slowly.

### Secant Method

The secant method approximates the derivative using two previous observations.

$$
x_{n+1}
=
x_n-
f(x_n)
\frac{x_n-x_{n-1}}
{f(x_n)-f(x_{n-1})}
$$

It does not require an analytical derivative.

However, unconstrained secant iterations may leave the valid search interval.

### Newton-Raphson Method

Newton-Raphson uses the derivative of the objective function:

$$
\sigma_{n+1}
=
\sigma_n-
\frac{f(\sigma_n)}
{f'(\sigma_n)}
$$

For implied volatility:

$$
\sigma_{n+1}
=
\sigma_n-
\frac{V_{BS}(\sigma_n)-V_{\text{market}}}
{\operatorname{Vega}(\sigma_n)}
$$

Newton-Raphson can converge rapidly near a well-conditioned root.

However, low Vega can produce unstable or excessively large updates.

The current engine does not use Newton-Raphson.

## 9. Brent's Algorithm

Brent's method combines:

- Bisection.
- Secant interpolation.
- Inverse quadratic interpolation.

It maintains a bracket containing the root while attempting faster interpolation-based steps.

When an interpolation step is unsuitable, the algorithm can fall back to a safer bracket-reducing step.

This combination provides both numerical robustness and efficient convergence.

The engine uses SciPy's implementation:

```python
from scipy.optimize import brentq
```

Unlike Newton-Raphson, Brent's method does not require explicit calculation of Vega.

## 10. Search Interval

The implementation defines:

```python
sigma_min = 1e-8
sigma_max = 5.0
```

These values correspond to:

| Parameter | Decimal volatility | Percentage volatility |
|---|---:|---:|
| Minimum | 0.00000001 | 0.000001% |
| Maximum | 5.0 | 500% |

Before calling the solver, the engine verifies:

```python
if objective(sigma_min) * objective(sigma_max) > 0:
    raise ValueError(
        "Implied volatility outside search range."
    )
```

A sign change, or a zero at an endpoint, is required for the bracketed root-finding method.

A theoretically valid implied volatility may still be rejected if it lies outside the configured numerical interval.

The current engine does not dynamically expand its search bracket.

## 11. Solver Configuration

The numerical solver is configured as follows:

```python
iv = brentq(
    objective,
    sigma_min,
    sigma_max,
    xtol=1e-12,
    maxiter=1000
)
```

| Parameter | Value | Purpose |
|---|---:|---|
| Lower bracket | 1e-8 | Minimum volatility |
| Upper bracket | 5.0 | Maximum volatility |
| Absolute tolerance | 1e-12 | Root-location tolerance |
| Maximum iterations | 1000 | Iteration limit |
| Relative tolerance | SciPy default | Relative root-location tolerance |

The absolute tolerance controls the numerical root-location criterion.

It does not guarantee that the observed market price or the implied volatility is economically accurate to twelve decimal places.

Market data precision and model conditioning remain important.

## 12. Vega and Numerical Conditioning

From the implicit pricing relationship:

$$
V_{BS}(\sigma_{\text{imp}})
=
V_{\text{market}}
$$

Differentiating with respect to the market price gives:

$$
\frac{\partial V_{BS}}{\partial\sigma}
\frac{\partial\sigma_{\text{imp}}}
{\partial V_{\text{market}}}
=1
$$

Therefore:

$$
\boxed{
\frac{\partial\sigma_{\text{imp}}}
{\partial V_{\text{market}}}
=
\frac{1}{\operatorname{Vega}}
}
$$

For small price changes:

$$
\Delta\sigma_{\text{imp}}
\approx
\frac{\Delta V_{\text{market}}}
{\operatorname{Vega}}
$$

The Vega in these equations is the unscaled derivative with respect to decimal volatility.

The CN Quant Lab Greeks engine reports Vega per percentage point.

When using reported Vega:

$$
\Delta\sigma_{\text{pp}}
\approx
\frac{\Delta V_{\text{market}}}
{\operatorname{Vega}_{\text{reported}}}
$$

Low Vega makes implied volatility particularly sensitive to small pricing errors.

This problem frequently arises for deep in-the-money, deep out-of-the-money and short-dated options.

Brent's algorithm improves root-finding robustness but cannot eliminate the underlying economic ill-conditioning.

## 13. Numerical Example

Reference market parameters:

| Parameter | Value |
|---|---:|
| Spot price | 100 |
| Strike price | 100 |
| Maturity | 1 year |
| Risk-free rate | 5% |
| True volatility | 20% |

The discounted strike is:

$$
Ke^{-rT}=95.122942
$$

The call pricing bounds are:

$$
4.877058<C<100
$$

The put pricing bounds are:

$$
0<P<95.122942
$$

The theoretical Black-Scholes prices are:

| Instrument | Premium |
|---|---:|
| European call | 10.450584 |
| European put | 5.573526 |

Both prices satisfy the strict no-arbitrage bounds.

Using the unrounded Black-Scholes premiums as inputs, the numerical solver should recover an implied volatility of approximately 20%.

## 14. Sensitivity to Market Price

Consider the same at-the-money European call.

Its reported Vega is approximately:

$$
\nu_{\text{reported}}=0.375240
$$

A premium increase of 0.10 produces an approximate implied volatility increase of:

$$
\Delta\sigma_{\text{pp}}
\approx
\frac{0.10}{0.375240}
$$

$$
\Delta\sigma_{\text{pp}}
\approx0.2665
$$

The implied volatility would therefore increase approximately from 20% to 20.2665%, holding all other model inputs constant.

This is a local sensitivity approximation rather than an exact numerical inversion.

## 15. Python Implementation

Core function:

```python
implied_volatility(
    market_price, S, K, T, r,
    option_type="call"
)
```

The implementation follows this sequence:

1. Validate spot, strike and maturity.
2. Validate the option type.
3. Calculate the discounted strike.
4. Calculate the strict pricing bounds.
5. Reject invalid market premiums.
6. Define the Black-Scholes pricing objective.
7. Establish the volatility search interval.
8. Verify the root bracket.
9. Execute Brent's algorithm.
10. Return the recovered implied volatility.

The objective function is:

```python
def objective(sigma):

    theoretical_price = black_scholes(
        S, K, T, r, sigma, option_type
    )

    return theoretical_price - market_price
```

The function returns a single numerical volatility expressed as a decimal.

For example, a returned value of 0.20 corresponds to 20% annualized implied volatility.

## 16. Volatility Recovery Validation

The standalone demonstration generates theoretical option prices using known volatility parameters.

The following reference volatilities are tested:

- 10%.
- 20%.
- 30%.
- 50%.

Each volatility is tested for both European calls and puts.

This produces eight recovery cases.

The recovery error is defined as:

$$
\epsilon=
|\sigma_{\text{recovered}}-\sigma_{\text{true}}|
$$

The demonstration requires:

$$
\epsilon<10^{-8}
$$

The corresponding Python assertion is:

```python
assert error < 1e-8
```

This round-trip validation verifies numerical consistency between the Black-Scholes pricing engine and the implied volatility solver.

Because both functions use the same pricing model, the test does not constitute independent empirical model validation.

## 17. Put-Call Implied Volatility Consistency

For European options with identical strikes and maturities:

$$
C-P=S-Ke^{-rT}
$$

If call and put premiums satisfy this relationship under consistent market inputs, their Black-Scholes implied volatilities should coincide.

Differences between observed call and put implied volatilities may result from:

- Bid-ask spreads.
- Stale or asynchronous market quotes.
- Incorrect dividend assumptions.
- Inconsistent financing assumptions.
- Differences in exercise conventions.
- Market microstructure effects.

Implied volatility comparisons require consistent pricing assumptions and reliable market data.

## 18. Trading and Structuring Applications

### Volatility trading

Traders frequently express option prices in implied volatility rather than absolute premium.

This facilitates comparisons across strikes and maturities.

### Relative-value analysis

Implied volatility can be compared across:

- Different strikes.
- Different maturities.
- Related underlying assets.
- Historical volatility regimes.
- Comparable option contracts.

A higher implied volatility does not automatically imply that an option is overpriced.

### Volatility risk premium

A simplified ex-post variance risk premium measure is:

$$
VRP=
\sigma_{\text{implied}}^2-
\sigma_{\text{realized}}^2
$$

The implied and realized variance measures must refer to comparable horizons.

This measure is illustrative. A single option's Black-Scholes implied variance is not equivalent to a model-free variance swap rate.

### Market making

Implied volatility supports option quoting, relative-value monitoring and volatility risk management.

### Structuring

Volatility inputs influence the valuation and hedging of structured products.

More complex products may require a calibrated volatility surface and advanced stochastic models.

## 19. Bid-Ask Implied Volatility

For a valid bid and ask premium:

$$
V_{\text{bid}}\leq V_{\text{ask}}
$$

The corresponding implied volatility relationship is:

$$
\sigma_{\text{bid}}\leq\sigma_{\text{ask}}
$$

This follows from the strict monotonicity of Black-Scholes prices with respect to volatility.

A midpoint premium can be defined as:

$$
V_{\text{mid}}=
\frac{V_{\text{bid}}+V_{\text{ask}}}{2}
$$

The midpoint implied volatility is obtained by numerically inverting that premium.

Because the pricing function is nonlinear, midpoint implied volatility is not generally equal to the arithmetic average of bid and ask implied volatilities.

The current engine accepts a single premium per invocation. Bid-ask volatility analysis requires separate calls to the solver.

## 20. Connection to the Volatility Surface

Implied volatility generally varies with strike and maturity in observed option markets:

$$
\sigma_{\text{imp}}=\sigma_{\text{imp}}(K,T)
$$

The implied volatility engine can be applied repeatedly across a grid of option premiums.

This produces a collection of implied volatility observations.

These observations provide the foundation for:

- Volatility smiles.
- Volatility skews.
- Volatility term structures.
- Volatility surfaces.

Surface construction is handled separately by the volatility surface engine.

## 21. Model Limitations

The current implementation assumes:

- European exercise.
- No dividends.
- Constant interest rates.
- Black-Scholes pricing dynamics.
- Positive finite implied volatility.
- A fixed numerical search interval.

Additional limitations include:

- No adaptive bracket expansion.
- No explicit solver diagnostics returned to the caller.
- No explicit comprehensive finite-value validation.
- No automatic adjustment for bid-ask spreads.
- No dividend or foreign interest rate adjustment.
- No explicit market microstructure model.
- No joint arbitrage validation across option strikes and maturities.

The implied volatility extracted by the engine is conditional on the selected pricing model.

A successful numerical inversion does not establish that Black-Scholes accurately describes the underlying asset dynamics.

## 22. Further Research

Potential extensions include:

- Adaptive volatility search brackets.
- Hybrid Newton-Brent solvers.
- Implied volatility solver diagnostics.
- Bid-ask volatility intervals.
- Black-76 implied volatility.
- Garman-Kohlhagen FX implied volatility.
- Dividend-adjusted equity option pricing.
- Bachelier normal implied volatility.
- SVI volatility surface calibration.
- SABR volatility modelling.
- Arbitrage-free surface interpolation.

These extensions represent future research opportunities rather than current engine functionality.

## 23. Academic References

- Black, F. and Scholes, M. (1973). The Pricing of Options and Corporate Liabilities. Journal of Political Economy, 81(3), 637–654.
- Brent, R. P. (1973). Algorithms for Minimization Without Derivatives. Prentice-Hall.
- Jäckel, P. (2015). Let's Be Rational. Wilmott, 2015(75), 40–53.
- Gatheral, J. (2006). The Volatility Surface: A Practitioner's Guide. Wiley.
- Hull, J. C. Options, Futures, and Other Derivatives.

### Technical Reference

SciPy Brent root-finding documentation:

https://docs.scipy.org/doc/scipy/reference/generated/scipy.optimize.brentq.html

---

CN Quant Lab — Quantitative Methodology Series

Chapter 04 / 11
