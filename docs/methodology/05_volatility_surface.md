
# 05 — Implied Volatility Surface and Market Structure

## 1. Overview

The volatility surface engine constructs a synthetic implied volatility surface across multiple strikes and maturities.

Source: `engines/pricing/volatility_surface.py`

The engine combines:

- Parametric volatility modelling.
- Strike and maturity grids.
- Forward-based option selection.
- Black-Scholes option pricing.
- Numerical implied volatility inversion.
- Volatility recovery validation.
- Structured financial data representation.

The objective is to demonstrate how volatility varies across option contracts and how an implied volatility surface can be reconstructed from option premiums.

The current implementation generates synthetic market premiums rather than calibrating a surface to observed market quotes.

## 2. From Constant Volatility to a Volatility Surface

The standard Black-Scholes model assumes constant volatility:

$$
\sigma=\text{constant}
$$

However, observed option prices generally imply different volatilities depending on strike and maturity.

Consequently:

$$
\sigma_{\text{imp}}=\sigma_{\text{imp}}(K,T)
$$

A volatility surface represents the relationship between:

- Strike price.
- Time to maturity.
- Implied volatility.

The surface is an important representation of market pricing across the option universe.

It does not directly represent a probability distribution of future realized volatility.

## 3. Moneyness

Moneyness measures the relationship between an option's strike and the underlying asset price.

The current engine uses spot moneyness:

$$
m=\frac{K}{S}
$$

Therefore:

$$
K=mS
$$

Log-moneyness is defined as:

$$
x=\ln(m)=\ln\left(\frac{K}{S}\right)
$$

| Moneyness | Interpretation |
|---|---|
| m below 1 | Strike below spot |
| m equal to 1 | At-the-money spot |
| m above 1 | Strike above spot |

The interpretation of in-the-money and out-of-the-money depends on whether the instrument is a call or a put.

Log-moneyness provides a convenient dimensionless coordinate for modelling volatility across strikes.

## 4. Forward Moneyness

Under the non-dividend-paying Black-Scholes framework, the theoretical forward price is:

$$
F_{0,T}=Se^{rT}
$$

Forward log-moneyness is:

$$
k=\ln\left(\frac{K}{F_{0,T}}\right)
$$

Forward and spot log-moneyness are related by:

$$
k=x-rT
$$

Professional volatility surface models frequently use forward log-moneyness because it accounts for financing and maturity.

The current synthetic volatility formula uses spot log-moneyness.

However, option selection is performed relative to the forward price.

These two conventions should not be confused.

## 5. Synthetic Volatility Model

The engine constructs volatility using the following parametric function:

$$
\sigma_{\text{raw}}(m,T)
=
\sigma_0
+a\ln(m)
+b\ln(m)^2
+c\sqrt{T}
$$

Where:

| Parameter | Symbol | Interpretation |
|---|---|---|
| Base volatility | sigma_0 | Baseline volatility parameter |
| Skew | a | Linear log-moneyness effect |
| Curvature | b | Quadratic log-moneyness effect |
| Term structure | c | Maturity-dependent effect |

The final volatility is:

$$
\boxed{
\sigma(m,T)
=
\max\left(
\sigma_0+a\ln(m)+b\ln(m)^2+c\sqrt{T},
0.01
\right)
}
$$

The minimum volatility floor is 1%.

This prevents the synthetic formula from producing non-positive volatility inputs.

The floor does not guarantee absence of arbitrage.

## 6. Default Model Parameters

The default configuration used in CN Quant Lab is:

| Parameter | Default |
|---|---:|
| Spot price | 100 |
| Risk-free rate | 5% |
| Base volatility | 20% |
| Skew | -0.15 |
| Curvature | 0.40 |
| Term structure | 0.025 |
| Minimum volatility | 1% |

The skew, curvature and term structure parameters are synthetic modelling coefficients.

They are not estimated from historical or observed option market data.

## 7. Base Volatility

The base volatility parameter shifts the raw volatility surface vertically.

Ignoring the volatility floor:

$$
\frac{\partial\sigma}{\partial\sigma_0}=1
$$

Increasing base volatility by one percentage point increases every unconstrained surface node by one percentage point.

This represents a simplified parallel volatility shock.

At spot moneyness equal to one:

$$
\ln(1)=0
$$

Therefore:

$$
\sigma_{\text{ATM spot}}(T)
=
\sigma_0+c\sqrt{T}
$$

The base volatility is not necessarily equal to the actual at-the-money volatility because the maturity adjustment remains present.

With the default parameters and a one-year maturity:

$$
\sigma_{\text{ATM spot}}
=
0.20+0.025=0.225
$$

The resulting implied volatility is 22.5%.

## 8. Volatility Skew

The skew parameter introduces an asymmetric relationship between implied volatility and log-moneyness.

The linear component is:

$$
a\ln(m)
$$

Let:

$$
x=\ln(m)
$$

Ignoring the volatility floor:

$$
\frac{\partial\sigma}{\partial x}
=
a+2bx
$$

At spot at-the-money:

$$
x=0
$$

Therefore:

$$
\left.
\frac{\partial\sigma}{\partial x}
\right|_{x=0}
=a
$$

The skew coefficient represents the local slope at spot at-the-money.

A negative skew generally produces higher implied volatility for lower strikes around the at-the-money region.

### Equity market interpretation

Equity index options frequently exhibit negative volatility skew.

Potential economic explanations include:

- Demand for downside protection.
- Crash risk.
- Leverage effects.
- Asymmetric return distributions.
- Volatility risk premia.
- Market supply and demand.

These explanations motivate the synthetic skew parameter but are not explicitly modelled by the engine.

## 9. Volatility Smile and Curvature

The curvature component is:

$$
b\ln(m)^2
$$

Ignoring the volatility floor:

$$
\frac{\partial^2\sigma}{\partial x^2}
=2b
$$

A positive curvature coefficient produces a convex volatility profile in log-moneyness.

This can generate a volatility smile in which options away from the central region have higher implied volatility.

A negative skew combined with positive curvature produces an asymmetric smile.

### Smile minimum

For positive curvature, the unconstrained minimum satisfies:

$$
a+2bx=0
$$

Therefore:

$$
x^*=-\frac{a}{2b}
$$

The corresponding spot moneyness is:

$$
m^*=\exp\left(-\frac{a}{2b}\right)
$$

Using the default parameters:

$$
x^*=
-\frac{-0.15}{2(0.40)}
=0.1875
$$

$$
m^*=e^{0.1875}\approx1.2062
$$

The continuous synthetic smile therefore reaches its unconstrained minimum around a strike equal to 120.62% of spot.

The minimum observed on the discrete strike grid may differ slightly.

## 10. Volatility Term Structure

The maturity-dependent component is:

$$
c\sqrt{T}
$$

Ignoring the volatility floor:

$$
\frac{\partial\sigma}{\partial T}
=
\frac{c}{2\sqrt{T}}
$$

A positive term structure coefficient generates increasing implied volatility with maturity.

A negative coefficient generates decreasing implied volatility with maturity.

The square-root functional form produces a larger marginal maturity effect at shorter maturities.

### Financial interpretation

Observed volatility term structures may reflect:

- Scheduled economic announcements.
- Earnings events.
- Monetary policy decisions.
- Short-term market stress.
- Long-term uncertainty.
- Volatility risk premia.

A rising or falling volatility term structure should not automatically be interpreted as a forecast of future spot volatility.

The current model imposes a simplified deterministic maturity relationship.

## 11. Numerical Volatility Smile Example

Consider:

- Spot price: 100.
- Maturity: 1 year.
- Base volatility: 20%.
- Skew: -0.15.
- Curvature: 0.40.
- Term structure: 0.025.

For a strike of 80:

$$
m=0.8
$$

$$
x=\ln(0.8)\approx-0.223144
$$

The synthetic volatility is:

$$
\sigma
=
0.20
-0.15(-0.223144)
+0.40(-0.223144)^2
+0.025
$$

$$
\sigma\approx0.278389
$$

The resulting volatility is approximately 27.84%.

Illustrative smile:

| Strike | Spot moneyness | Synthetic volatility |
|---:|---:|---:|
| 80 | 0.80 | 27.84% |
| 90 | 0.90 | 24.52% |
| 100 | 1.00 | 22.50% |
| 110 | 1.10 | 21.43% |
| 120 | 1.20 | 21.09% |

The default parameterization produces higher volatility for downside strikes.

## 12. Strike and Maturity Grid

The engine constructs a discrete grid of spot moneyness and maturity observations.

The default moneyness grid contains 31 observations between:

$$
m_{\min}=0.75
$$

$$
m_{\max}=1.25
$$

For a spot price of 100, this corresponds to strikes between 75 and 125.

The default maturity grid contains nine observations:

| Maturity | Years |
|---|---:|
| Approximately 1 month | 0.0833 |
| Approximately 2 months | 0.1667 |
| 3 months | 0.25 |
| 6 months | 0.50 |
| 9 months | 0.75 |
| 1 year | 1.00 |
| 18 months | 1.50 |
| 2 years | 2.00 |
| 3 years | 3.00 |

The total number of synthetic option observations is:

$$
31\times9=279
$$

Each observation represents an individual strike-maturity combination.

## 13. Out-of-the-Money Option Selection

For each maturity, the theoretical forward price is:

$$
F=Se^{rT}
$$

The engine selects the option type according to:

```python
option_type = (
    "put" if K < forward else "call"
)
```

The selection convention is:

| Strike relative to forward | Selected option |
|---|---|
| K below F | Put |
| K equal to F | Call |
| K above F | Call |

Options are therefore selected using forward moneyness.

At equality, the selected call is at-the-money forward rather than strictly out-of-the-money.

### Financial motivation

Using out-of-the-money options is a common convention in volatility surface construction.

It can reduce problems associated with extracting small time values from deeply in-the-money option premiums.

However, out-of-the-money options may still have low Vega, wide bid-ask spreads or poor liquidity.

The selection convention does not eliminate numerical or market data risks.

## 14. Synthetic Option Pricing

For each strike and maturity, the engine first generates a synthetic volatility.

It then calculates a theoretical option premium using Black-Scholes:

$$
V_{\text{synthetic}}
=
V_{BS}(S,K,T,r,\sigma_{\text{original}})
$$

The implementation is:

```python
market_price = black_scholes(
    S, K, T, r,
    true_vol, option_type
)
```

Although the internal variable is named `market_price`, the premium is synthetic.

It is not retrieved from an exchange or financial market data provider.

## 15. Implied Volatility Recovery

The synthetic premium is passed to the implied volatility engine:

```python
iv = implied_volatility(
    market_price,
    S, K, T, r,
    option_type
)
```

The numerical solver searches for:

$$
V_{BS}(\sigma_{\text{recovered}})
-
V_{\text{synthetic}}
=0
$$

Under exact arithmetic and successful inversion:

$$
\sigma_{\text{recovered}}
=
\sigma_{\text{original}}
$$

This process demonstrates the complete relationship between volatility inputs, theoretical option premiums and numerical implied volatility extraction.

## 16. Recovery Error

For each surface node, the engine calculates:

$$
\epsilon_i=
|\sigma_{\text{recovered},i}
-\sigma_{\text{original},i}|
$$

The maximum recovery error is:

$$
\epsilon_{\max}
=
\max_i\epsilon_i
$$

The standalone validation requires:

$$
\epsilon_{\max}<10^{-6}
$$

This threshold is expressed in decimal volatility units.

It corresponds to 0.0001 volatility percentage points.

The test evaluates numerical round-trip consistency.

It does not demonstrate empirical calibration accuracy or absence of arbitrage.

## 17. Error Handling

If the implied volatility solver raises a ValueError, the engine assigns:

```python
except ValueError:
    iv = np.nan
```

This allows the surface construction process to continue even when an individual inversion fails.

The missing value identifies an unsuccessful numerical recovery.

Potential causes include:

- Numerical pricing saturation.
- Extremely low time value.
- Invalid pricing bounds.
- Volatility outside the solver search interval.

Other exception types are not explicitly caught by this block.

Failed observations should be monitored rather than silently interpreted as valid volatility values.

## 18. Output Data Structure

The engine returns a Pandas DataFrame containing the following fields:

| Column | Description |
|---|---|
| Maturity | Remaining maturity in years |
| Strike | Option exercise price |
| Moneyness | Strike divided by spot |
| Option Type | Selected call or put |
| Synthetic Price | Black-Scholes generated premium |
| Original Volatility | Input synthetic volatility |
| Implied Volatility | Numerically recovered volatility |
| Recovery Error | Absolute volatility recovery error |

The structured output supports:

- Interactive visualization.
- Data filtering.
- Numerical diagnostics.
- Smile extraction.
- Term structure analysis.
- CSV export through the application interface.

## 19. Surface Visualization

The CN Quant Lab interface presents the volatility information through multiple complementary visualizations.

### Three-dimensional volatility surface

The three axes represent:

- Moneyness.
- Time to maturity.
- Implied volatility.

The surface illustrates how volatility varies jointly across strike and maturity.

### Volatility smile

A smile is a fixed-maturity cross-section:

$$
\sigma(K,T^*)
$$

It isolates the strike dimension.

### Volatility term structure

A term structure is a fixed-strike or fixed-moneyness cross-section:

$$
\sigma(K^*,T)
$$

It isolates the maturity dimension.

### Heatmap

A heatmap represents implied volatility using color intensity across the strike-maturity grid.

These visualizations describe the synthetic model output rather than observed market conditions.

## 20. Total Implied Variance

Professional volatility surface analysis frequently uses total implied variance:

$$
w(k,T)=\sigma_{\text{imp}}(k,T)^2T
$$

Total variance is dimensionless and incorporates the option maturity.

For example, with volatility equal to 20% and maturity equal to one year:

$$
w=0.20^2(1)=0.04
$$

For the same volatility and a two-year maturity:

$$
w=0.20^2(2)=0.08
$$

Total variance is important for volatility interpolation and static arbitrage analysis.

The current engine models volatility directly rather than total implied variance.

## 21. Static Arbitrage Considerations

A positive volatility surface is not necessarily arbitrage-free.

An economically consistent surface must satisfy additional restrictions.

### Vertical spread arbitrage

For a fixed maturity, European call prices should be non-increasing with strike:

$$
\frac{\partial C}{\partial K}\leq0
$$

### Butterfly arbitrage

European call prices should be convex with respect to strike:

$$
\frac{\partial^2C}{\partial K^2}\geq0
$$

Negative strike convexity can imply butterfly arbitrage.

### Calendar spread arbitrage

Under the standard proportional-carry framework, total implied variance should be non-decreasing with maturity at fixed forward log-moneyness:

$$
\frac{\partial w(k,T)}{\partial T}\geq0
$$

The exact interpretation requires consistent forward, discounting and carry conventions.

### Current implementation

The synthetic volatility function does not explicitly enforce these conditions.

The volatility floor ensures positive volatility but does not guarantee static arbitrage consistency.

The successful recovery of implied volatility at every individual node is insufficient to establish an arbitrage-free surface.

## 22. Risk-Neutral Probability Density

Under appropriate regularity assumptions, the Breeden-Litzenberger relationship connects European call prices to the risk-neutral terminal probability density:

$$
q(K)
=
e^{rT}
\frac{\partial^2C(K,T)}{\partial K^2}
$$

This relationship explains why strike convexity is economically important.

A negative second derivative would imply a negative probability density, which is inconsistent with an arbitrage-free pricing framework.

Extracting a risk-neutral probability density is not currently implemented in CN Quant Lab.

It represents a potential extension of the volatility surface engine.

## 23. Volatility Surface Dynamics

A static volatility surface does not describe how implied volatility evolves when market prices change.

Two common simplified market conventions are:

### Sticky strike

Implied volatility remains approximately unchanged at a fixed absolute strike following a spot movement.

### Sticky delta

Implied volatility remains approximately unchanged at a fixed option delta following a spot movement.

These assumptions can produce different option price sensitivities and hedging outcomes.

The current engine does not implement a dynamic sticky-strike or sticky-delta framework.

Its surface is regenerated from the selected synthetic parameters.

## 24. Trading and Structuring Applications

### Options market making

Volatility surfaces provide a common framework for quoting and comparing option premiums across strikes and maturities.

### Skew trading

Traders may construct positions with exposure to changes in the relative volatility of downside and upside strikes.

### Risk reversals

A risk reversal combines call and put exposures to express directional and volatility-skew views.

### Butterfly strategies

Butterfly structures can provide exposure to volatility curvature, depending on their construction and market conditions.

### Calendar spreads

Calendar spreads provide exposure to differences in option pricing across maturities.

### Structured products

Structured product valuation frequently requires volatility information across multiple strikes and maturities.

Examples include:

- Capital-protected products.
- Barrier options.
- Autocallable products.
- Equity-linked notes.

These applications motivate volatility surface modelling.

The current engine does not independently price these exotic structured products.

## 25. Python Implementation

Core function:

```python
generate_volatility_surface(
    S=100,
    r=0.05,
    base_vol=0.20,
    skew=-0.15,
    curvature=0.40,
    term_structure=0.025
)
```

The calculation sequence is:

1. Construct the maturity grid.
2. Construct the moneyness grid.
3. Calculate the strike for each moneyness.
4. Calculate log-moneyness.
5. Generate synthetic volatility.
6. Apply the minimum volatility floor.
7. Calculate the theoretical forward price.
8. Select the option type.
9. Calculate the synthetic Black-Scholes premium.
10. Recover implied volatility using Brent's method.
11. Calculate the recovery error.
12. Store the observation.
13. Return the complete DataFrame.

The volatility surface engine depends on:

- NumPy.
- Pandas.
- Black-Scholes pricing engine.
- Implied volatility engine.

## 26. Computational Complexity

Let:

- M denote the number of maturities.
- N denote the number of strike observations.
- I denote the average number of root-finding iterations.

The number of surface observations is:

$$
MN
$$

The approximate computational complexity is:

$$
O(MNI)
$$

The output memory requirement is:

$$
O(MN)
$$

The current implementation processes individual surface nodes sequentially.

Potential performance improvements include vectorized pricing, parallel numerical inversion and caching.

## 27. Numerical Validation

The standalone demonstration performs the following checks:

```python
assert valid == len(df)

assert df["Recovery Error"].max() < 1e-6
```

The first assertion requires every generated observation to have a successfully recovered implied volatility.

The second assertion verifies the maximum numerical recovery error.

The default surface contains 279 observations.

The validation also reports:

- Total option observations.
- Successful implied volatility inversions.
- Minimum recovered volatility.
- Maximum recovered volatility.
- Maximum recovery error.

These checks establish numerical consistency between the synthetic volatility generator, Black-Scholes pricing and implied volatility inversion.

## 28. Model Limitations

The current engine has several important limitations:

- Synthetic rather than observed market option premiums.
- No empirical parameter calibration.
- No explicit static arbitrage constraints.
- Simplified polynomial log-moneyness relationship.
- Simplified square-root maturity relationship.
- No bid-ask spread modelling.
- No liquidity weighting.
- No dividend adjustment.
- Constant interest rates.
- No volatility surface dynamics.
- No explicit interpolation or extrapolation methodology.
- No stochastic volatility process.
- No independent empirical validation.

The surface should therefore be interpreted as an educational and numerical research framework.

It is not a production-ready market-calibrated volatility surface.

## 29. Further Research

### SVI — Stochastic Volatility Inspired

SVI parameterizes total implied variance as a function of forward log-moneyness.

A common raw SVI representation is:

$$
w(k)
=
a+b\left[
\rho(k-m)
+\sqrt{(k-m)^2+\eta^2}
\right]
$$

Appropriate parameter restrictions and calibration procedures are required to control arbitrage.

### SSVI — Surface SVI

SSVI extends the modelling framework across maturities and provides conditions for controlling static arbitrage.

### SABR

SABR introduces stochastic volatility dynamics and is widely used in interest rate and other derivatives markets.

### Heston

The Heston model introduces a stochastic variance process and correlation between spot and variance.

### Dupire local volatility

Local volatility models derive a state-dependent volatility function from an appropriately smooth and arbitrage-consistent option price surface.

### Market calibration

A future market-calibrated engine could incorporate:

- Observed option chains.
- Bid-ask quote filtering.
- Forward curve estimation.
- Dividend adjustments.
- Liquidity and Vega weighting.
- Numerical optimization.
- Arbitrage constraints.
- Calibration error diagnostics.

These models and techniques are proposed research extensions.

They are not implemented in the current volatility surface engine.

## 30. Academic References

- Gatheral, J. (2006). The Volatility Surface: A Practitioner's Guide. Wiley.
- Gatheral, J. and Jacquier, A. (2014). Arbitrage-Free SVI Volatility Surfaces. Quantitative Finance, 14(1), 59–71.
- Hagan, P. S. et al. (2002). Managing Smile Risk. Wilmott Magazine.
- Heston, S. L. (1993). A Closed-Form Solution for Options with Stochastic Volatility with Applications to Bond and Currency Options. Review of Financial Studies, 6(2), 327–343.
- Dupire, B. (1994). Pricing with a Smile. Risk.
- Breeden, D. T. and Litzenberger, R. H. (1978). Prices of State-Contingent Claims Implicit in Option Prices. Journal of Business, 51(4), 621–651.
- Hull, J. C. Options, Futures, and Other Derivatives.

---

CN Quant Lab — Quantitative Methodology Series

Chapter 05 / 11
