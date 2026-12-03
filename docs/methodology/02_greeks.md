
# 02 — Greeks and Option Risk Sensitivities

## 1. Overview

The Greeks engine calculates analytical sensitivities of European options under the Black-Scholes framework.

Source: `engines/pricing/greeks.py`

The engine quantifies the exposure of an option to changes in the underlying asset price, volatility, time and interest rates.

These sensitivities are fundamental to derivatives trading, market making, structuring and portfolio risk management.

## 2. Mathematical Framework

Let the option value be:

$$
V=V(S,K,T,r,\sigma)
$$

The Greeks measure partial derivatives of the option value with respect to individual risk factors.

The engine uses the same assumptions as the Black-Scholes pricing engine, including constant volatility, constant interest rates and no dividends.

Define:

$$
d_1=\frac{\ln(S/K)+(r+\sigma^2/2)T}{\sigma\sqrt{T}}
$$

$$
d_2=d_1-\sigma\sqrt{T}
$$

The standard normal probability density function is:

$$
\phi(x)=\frac{1}{\sqrt{2\pi}}e^{-x^2/2}
$$

The cumulative distribution function is:

$$
N(x)=\int_{-\infty}^{x}\phi(u)du
$$

## 3. Delta — Directional Risk

### Mathematical definition

$$
\Delta=\frac{\partial V}{\partial S}
$$

### Analytical formulas

European call:

$$
\Delta_C=N(d_1)
$$

European put:

$$
\Delta_P=N(d_1)-1
$$

### Financial interpretation

Delta measures the local change in option value associated with a one-unit change in the underlying asset price.

For standard long European options:

- Call delta is between 0 and 1.
- Put delta is between -1 and 0.
- Deep in-the-money calls approach a delta of 1.
- Deep out-of-the-money calls approach a delta of 0.

Delta is not constant because it depends on spot, volatility, maturity and interest rates.

### Delta hedging

For a portfolio containing q options with contract multiplier m:

$$
\Delta_{\text{portfolio}}=qm\Delta
$$

The corresponding underlying hedge is:

$$
h=-qm\Delta
$$

For example, a short position of 100 calls with delta 0.60 and a unit contract multiplier requires a long position of 60 underlying units to achieve initial delta neutrality.

Delta neutrality does not eliminate gamma, volatility, time or jump risk.

## 4. Gamma — Convexity Risk

### Mathematical definition

$$
\Gamma=\frac{\partial^2V}{\partial S^2}
=\frac{\partial\Delta}{\partial S}
$$

### Analytical formula

$$
\Gamma_C=\Gamma_P=
\frac{\phi(d_1)}{S\sigma\sqrt{T}}
$$

### Derivation

Starting from call delta:

$$
\Delta_C=N(d_1)
$$

Applying the chain rule:

$$
\frac{\partial\Delta_C}{\partial S}
=
\phi(d_1)\frac{\partial d_1}{\partial S}
$$

Since:

$$
\frac{\partial d_1}{\partial S}
=
\frac{1}{S\sigma\sqrt{T}}
$$

The analytical gamma formula follows directly.

### Financial interpretation

Gamma measures how rapidly delta changes when the underlying price moves.

Long standard European calls and puts have positive gamma.

Short standard European options have negative gamma.

Positive gamma creates convex exposure to underlying price movements.

Negative gamma requires potentially costly hedge adjustments during large market movements.

Gamma can become particularly large near expiry for options close to the strike.

### Trading application

A delta-neutral portfolio can still experience substantial losses if it has negative gamma and the underlying moves sharply.

Gamma therefore determines the stability of a delta hedge and influences rebalancing frequency.

## 5. Vega — Volatility Risk

### Mathematical definition

$$
\nu=\frac{\partial V}{\partial\sigma}
$$

### Analytical formula

$$
\nu_C=\nu_P=S\phi(d_1)\sqrt{T}
$$

### Implementation convention

The engine reports Vega per one percentage point of annualized volatility:

$$
\nu_{\text{reported}}=
\frac{S\phi(d_1)\sqrt{T}}{100}
$$

For example, a reported Vega of 0.40 implies an approximate increase of 0.40 in option value when volatility increases from 20% to 21%, holding other inputs constant.

### Financial interpretation

Vega measures exposure to changes in implied volatility.

Long standard European options have positive Vega.

Short standard European options have negative Vega.

Vega is generally concentrated around at-the-money options and can be substantial for longer maturities.

### Trading application

Vega is essential for:

- Volatility trading.
- Options market making.
- Calendar spreads.
- Volatility surface risk management.
- Structured product hedging.

The current engine calculates sensitivity to a single volatility parameter rather than separate volatility surface nodes.

## 6. Theta — Time Decay

### Mathematical definition

Let t denote calendar time and T denote remaining maturity.

$$
\Theta=\frac{\partial V}{\partial t}
=-\frac{\partial V}{\partial T}
$$

### European call

$$
\Theta_C=
-\frac{S\phi(d_1)\sigma}{2\sqrt{T}}
-rKe^{-rT}N(d_2)
$$

### European put

$$
\Theta_P=
-\frac{S\phi(d_1)\sigma}{2\sqrt{T}}
+rKe^{-rT}N(-d_2)
$$

### Implementation convention

The engine reports daily Theta using a 365-calendar-day convention:

$$
\Theta_{\text{daily}}=\frac{\Theta_{\text{annual}}}{365}
$$

### Financial interpretation

Theta measures the local change in option value as calendar time passes, holding other market parameters constant.

Long options often have negative Theta because their remaining optionality decreases as expiry approaches.

However, Theta is not universally negative. Certain deep in-the-money European puts can have positive Theta.

### Trading application

Theta is relevant for:

- Time decay strategies.
- Short volatility positions.
- Calendar spreads.
- Options carry analysis.
- Daily portfolio PnL attribution.

The reported daily Theta is a local derivative approximation, not an exact one-day repricing.

## 7. Rho — Interest Rate Risk

### Mathematical definition

$$
\rho=\frac{\partial V}{\partial r}
$$

### European call

$$
\rho_C=KTe^{-rT}N(d_2)
$$

### European put

$$
\rho_P=-KTe^{-rT}N(-d_2)
$$

### Implementation convention

The engine reports Rho per one percentage point of interest rates:

$$
\rho_{\text{reported}}=\frac{\rho}{100}
$$

A reported Rho of 0.50 implies an approximate increase of 0.50 in option value following a rate increase from 5% to 6%.

A one-basis-point rate sensitivity is therefore the reported Rho divided by 100.

### Financial interpretation

Higher interest rates reduce the present value of the strike payment.

Consequently, under the current model:

- European call Rho is positive.
- European put Rho is negative.

Rho becomes particularly relevant for longer-dated derivatives.

The current engine assumes a single constant interest rate rather than a full discount curve.

## 8. Relationship Between the Greeks

Differentiating put-call parity:

$$
C-P=S-Ke^{-rT}
$$

With respect to spot:

$$
\Delta_C-\Delta_P=1
$$

Differentiating again:

$$
\Gamma_C=\Gamma_P
$$

Differentiating with respect to volatility:

$$
\nu_C=\nu_P
$$

Differentiating with respect to interest rates:

$$
\rho_C-\rho_P=KTe^{-rT}
$$

The final relationship must be divided by 100 when comparing the reported Rho values.

These identities provide useful analytical consistency checks.

## 9. Delta-Gamma PnL Approximation

A second-order Taylor expansion provides a local approximation of option PnL:

$$
\Delta V\approx
\Delta\Delta S
+\frac{1}{2}\Gamma(\Delta S)^2
+\nu\Delta\sigma
+\Theta\Delta t
+\rho\Delta r
$$

When using the engine's reported units:

$$
\Delta V\approx
\Delta\Delta S
+\frac{1}{2}\Gamma(\Delta S)^2
+\nu_{\text{reported}}\Delta\sigma_{\text{pp}}
+\Theta_{\text{daily}}\Delta t_{\text{days}}
+\rho_{\text{reported}}\Delta r_{\text{pp}}
$$

Here pp denotes percentage points.

This approximation omits higher-order sensitivities and cross-factor interactions.

Large market shocks should therefore be evaluated using full repricing.

## 10. Gamma-Theta Relationship

The Black-Scholes PDE can be expressed using Greeks:

$$
\Theta+\frac{1}{2}\sigma^2S^2\Gamma
+rS\Delta-rV=0
$$

This equation uses annual Theta.

Rearranging:

$$
\Theta=
rV-rS\Delta-\frac{1}{2}\sigma^2S^2\Gamma
$$

This relationship explains the trade-off between convexity and time decay under the model.

For a continuously delta-hedged long option, after accounting for financing, the idealized instantaneous PnL associated with a difference between realized and model variance is approximately:

$$
dPnL=
\frac{1}{2}\Gamma S^2
(\sigma_{\text{realized}}^2-\sigma_{\text{model}}^2)dt
$$

This result assumes continuous hedging, no transaction costs, no jumps and no changes in other model parameters.

It provides a theoretical foundation for volatility trading.

## 11. Python Implementation

Core function:

```python
calculate_greeks(
    S, K, T, r, sigma,
    option_type="call"
)
```

The implementation uses:

- NumPy for logarithms, exponentials and square roots.
- SciPy norm.cdf for the normal cumulative distribution.
- SciPy norm.pdf for the normal probability density.

Calculation sequence:

1. Validate spot, strike, maturity and volatility.
2. Validate the option type.
3. Calculate d1 and d2.
4. Calculate common Gamma and Vega.
5. Calculate the common Theta component.
6. Calculate option-specific Delta, Theta and Rho.
7. Apply reporting-unit conversions.
8. Return a dictionary of sensitivities.

Returned dictionary:

```python
{
    "Delta": delta,
    "Gamma": gamma,
    "Vega": vega,
    "Theta": theta / 365,
    "Rho": rho / 100
}
```

Vega has already been divided by 100 before the dictionary is constructed.

## 12. Numerical Benchmark

Reference parameters:

| Parameter | Value |
|---|---:|
| Spot | 100 |
| Strike | 100 |
| Maturity | 1 year |
| Risk-free rate | 5% |
| Volatility | 20% |

Expected analytical sensitivities:

| Greek | European Call | European Put |
|---|---:|---:|
| Delta | 0.636831 | -0.363169 |
| Gamma | 0.018762 | 0.018762 |
| Vega | 0.375240 | 0.375240 |
| Daily Theta | -0.017573 | -0.004542 |
| Rho | 0.532325 | -0.418905 |

Values are rounded for presentation.

## 13. Numerical Validation

Analytical Greeks can be independently approximated using finite differences.

### Delta

$$
\Delta\approx
\frac{V(S+h)-V(S-h)}{2h}
$$

### Gamma

$$
\Gamma\approx
\frac{V(S+h)-2V(S)+V(S-h)}{h^2}
$$

### Vega

$$
\nu_{\text{reported}}\approx
\frac{V(\sigma+h)-V(\sigma-h)}{200h}
$$

### Daily Theta

$$
\Theta_{\text{daily}}\approx
\frac{V(T-h)-V(T+h)}{730h}
$$

### Rho

$$
\rho_{\text{reported}}\approx
\frac{V(r+h)-V(r-h)}{200h}
$$

The step size h must balance truncation error and floating-point cancellation.

Finite-difference comparisons provide numerical consistency checks against the analytical formulas.

## 14. Trading and Structuring Applications

| Greek | Risk factor | Desk application |
|---|---|---|
| Delta | Direction | Underlying hedge |
| Gamma | Convexity | Hedge rebalancing |
| Vega | Volatility | Volatility exposure management |
| Theta | Time | Carry and decay analysis |
| Rho | Interest rates | Rate sensitivity management |

Portfolio sensitivities can be aggregated across positions using signed quantities and contract multipliers.

Aggregation must respect currency, underlying asset and risk-factor definitions.

Sensitivities across different underlying assets should not be combined indiscriminately.

## 15. Model Limitations

The current engine does not explicitly calculate:

- Vanna.
- Volga or Vomma.
- Charm.
- Speed.
- Color.
- Cross-Greeks.
- Volatility surface bucket sensitivities.
- Yield curve bucket sensitivities.

Additional limitations include:

- Constant volatility and interest rates.
- No dividend payments.
- European exercise only.
- Strictly positive maturity and volatility.
- Local rather than global risk approximations.
- No explicit liquidity or transaction-cost modelling.

Analytical Greeks are model-dependent sensitivities and should not be interpreted as guarantees of future PnL.

## 16. Further Research

Potential extensions include:

- Higher-order Greeks.
- Automatic differentiation.
- Volatility surface risk bucketing.
- Sticky-strike and sticky-delta conventions.
- FX option sensitivities.
- Stochastic volatility Greeks.
- Portfolio-level cross-asset risk aggregation.
- Scenario-based full repricing.

## 17. Academic References

- Black, F. and Scholes, M. (1973). The Pricing of Options and Corporate Liabilities.
- Merton, R. C. (1973). Theory of Rational Option Pricing.
- Hull, J. C. Options, Futures, and Other Derivatives.
- Natenberg, S. Option Volatility and Pricing.
- Taleb, N. N. Dynamic Hedging: Managing Vanilla and Exotic Options.

---

CN Quant Lab — Quantitative Methodology Series

Chapter 02 / 11
