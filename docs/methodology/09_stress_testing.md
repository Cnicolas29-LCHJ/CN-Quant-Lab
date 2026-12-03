
# 09 — Stress Testing and Scenario Analysis

## 1. Overview

The Stress Testing engine provides a deterministic framework for evaluating portfolio behaviour under adverse and extreme market conditions.

Source: `engines/risk/stress_testing.py`

The engine implements:

- Individual market risk factor shocks.
- Simultaneous multi-factor shocks.
- Full nonlinear portfolio revaluation.
- Hypothetical financial crisis scenarios.
- Two-dimensional stress matrices.
- Profit and loss attribution.
- Nonlinear interaction effects.
- Scenario validation and error handling.

The objective is to identify portfolio vulnerabilities that may not be sufficiently represented by conventional statistical risk measures.

## 2. Stress Testing versus Value at Risk

Value at Risk estimates a loss quantile under a specified probability distribution.

Expected Shortfall estimates the average loss within a selected distribution tail.

Stress testing evaluates portfolio behaviour under explicitly defined market conditions.

| Methodology | Main question |
|---|---|
| Value at Risk | What loss threshold corresponds to a given confidence level? |
| Expected Shortfall | How severe are losses in the selected tail? |
| Stress Testing | What happens if specific adverse market movements occur? |
| Reverse Stress Testing | Which market conditions would generate a critical loss? |

The current engine implements deterministic forward stress testing.

It does not assign probabilities to individual scenarios or implement automated reverse stress testing.

## 3. Portfolio Representation

The engine uses the portfolio representation introduced in the Option Strategies and Portfolio Risk engines.

Each position is represented by:

```python
(instrument_type, strike, quantity)
```

Supported instruments include:

- European calls.
- European puts.
- Underlying asset positions.

Signed quantities determine whether a position is long or short.

The initial portfolio value is:

$$
V_0=\sum_{i=1}^{n}q_iV_i(S,K_i,T,r,\sigma)
$$

The stress engine imports the existing vectorized portfolio valuation function.

This maintains valuation consistency across the risk management modules.

## 4. Market Risk Factors

The engine supports four independently configurable risk factors.

| Risk factor | Symbol | Shock convention |
|---|---|---|
| Underlying price | S | Relative percentage change |
| Implied volatility | sigma | Absolute decimal change |
| Interest rate | r | Absolute decimal change |
| Remaining maturity | T | Elapsed calendar days |

The risk factor state is represented mathematically by:

$$
\mathbf{x}=(S,\sigma,r,T)
$$

A stress scenario transforms the initial state into a new market state:

$$
\mathbf{x}^{*}=(S^{*},\sigma^{*},r^{*},T^{*})
$$

The portfolio is then fully revalued under the stressed conditions.

## 5. Underlying Price Shock

The stressed underlying price is calculated as:

$$
\boxed{
S^{*}=S(1+\delta_S)
}
$$

Where delta_S represents the proportional underlying price shock.

The implementation uses:

```python
shocked_S = S * (1 + spot_shock)
```

For an initial underlying price of 100:

| Spot shock | Stressed spot |
|---:|---:|
| -40% | 60 |
| -20% | 80 |
| -10% | 90 |
| 0% | 100 |
| +20% | 120 |
| +40% | 140 |

The engine requires the spot shock to be greater than -100%.

This ensures that the stressed underlying price remains strictly positive.

## 6. Volatility Shock

The stressed implied volatility is:

$$
\boxed{
\sigma^{*}=\sigma+\delta_{\sigma}
}
$$

The implementation uses:

```python
shocked_sigma = sigma + vol_shock
```

Volatility shocks are additive rather than multiplicative.

For an initial implied volatility of 20%:

| Volatility shock | Stressed volatility |
|---:|---:|
| -10 percentage points | 10% |
| -5 percentage points | 15% |
| 0 percentage points | 20% |
| +15 percentage points | 35% |
| +40 percentage points | 60% |

A shock of +10 percentage points increases volatility from 20% to 30%.

A relative increase of 10% would instead increase volatility from 20% to 22%.

These conventions must not be confused.

The engine rejects scenarios resulting in non-positive implied volatility.

## 7. Interest Rate Shock

The stressed interest rate is:

$$
\boxed{
r^{*}=r+\delta_r
}
$$

The implementation uses:

```python
shocked_r = r + rate_shock
```

Interest rate shocks are represented internally in decimal units.

One basis point is:

$$
1\text{ bp}=0.0001
$$

Therefore:

$$
100\text{ bps}=0.01
$$

For an initial interest rate of 5%:

| Rate shock | Stressed rate |
|---:|---:|
| -200 bps | 3% |
| -100 bps | 4% |
| +50 bps | 5.5% |
| +200 bps | 7% |
| +300 bps | 8% |

Negative interest rates are not inherently prohibited by the Black-Scholes framework used here.

The engine applies a single constant risk-free rate rather than a complete interest rate term structure.

## 8. Time Shock

The remaining maturity is reduced by the number of elapsed calendar days.

$$
\boxed{
T^{*}
=
\max\left(
T-\frac{d}{365},0
\right)
}
$$

Where d represents elapsed calendar days.

The implementation uses:

```python
shocked_T = max(
    T - days_elapsed / 365,
    0
)
```

For an initial maturity of one year:

| Elapsed days | Remaining maturity |
|---:|---:|
| 0 | 1.0000 |
| 30 | 0.9178 |
| 90 | 0.7534 |
| 180 | 0.5068 |
| 365 | 0.0000 |

Negative elapsed time is not permitted.

The engine also rejects scenarios extending beyond the original maturity.

At expiration, the portfolio valuation engine switches to terminal option payoffs.

The stress engine uses a 365-calendar-day convention.

The Portfolio Risk engine uses a configurable trading-day convention, with a default of 252 days.

These conventions must be reconciled when comparing risk horizons across modules.

## 9. Combined Market Shock

Consider the following initial market conditions:

$$
S=100
$$

$$
\sigma=20\%
$$

$$
r=5\%
$$

$$
T=1
$$

Apply the following simultaneous shocks:

- Spot: -20%.
- Volatility: +15 percentage points.
- Interest rate: +100 basis points.
- Elapsed time: 30 calendar days.

The resulting market state is:

$$
S^{*}=100(1-0.20)=80
$$

$$
\sigma^{*}=0.20+0.15=0.35
$$

$$
r^{*}=0.05+0.01=0.06
$$

$$
T^{*}=1-\frac{30}{365}
$$

$$
T^{*}\approx0.9178
$$

The portfolio is fully revalued using these four stressed market parameters simultaneously.

## 10. Full Nonlinear Revaluation

The initial portfolio value is:

$$
V_0=V(S,T,r,\sigma)
$$

The stressed portfolio value is:

$$
V^{*}=V(S^{*},T^{*},r^{*},\sigma^{*})
$$

The stress profit and loss is:

$$
\boxed{
PnL_{\text{stress}}=V^{*}-V_0
}
$$

The corresponding loss is:

$$
\boxed{
L_{\text{stress}}=-PnL_{\text{stress}}
}
$$

The implementation uses:

```python
initial_value = portfolio_value(
    legs, S, T, r, sigma
)

stressed_value = portfolio_value(
    legs,
    shocked_S,
    shocked_T,
    shocked_r,
    shocked_sigma
)

pnl = stressed_value - initial_value
```

The methodology does not rely exclusively on a first-order Greek approximation.

Instead, the complete theoretical option pricing function is evaluated under the stressed market state.

This is particularly important for large market shocks and nonlinear derivatives portfolios.

## 11. Numerical Example: Linear Portfolio

Consider 100 shares of an underlying asset trading at EUR 100.

The initial portfolio value is:

$$
V_0=100\times100=10,000
$$

Under a 30% negative spot shock:

$$
S^{*}=100(1-0.30)=70
$$

The stressed portfolio value becomes:

$$
V^{*}=100\times70=7,000
$$

Therefore:

$$
\boxed{
PnL_{\text{stress}}=-3,000
}
$$

For a pure underlying position, volatility, interest rate and maturity shocks do not directly affect the marked value in the current engine.

The underlying valuation is linear.

European option portfolios behave differently because their theoretical prices depend on all four model inputs.

## 12. Greek-Based Interpretation

For sufficiently small changes in market conditions, portfolio PnL can be approximated using a Taylor expansion.

$$
\begin{aligned}
\Delta V\approx{}&
\Delta_P\Delta S\\
&+\frac{1}{2}\Gamma_P(\Delta S)^2\\
&+\nu_P\Delta\sigma\\
&+\rho_P\Delta r\\
&+\Theta_P\Delta t
\end{aligned}
$$

Where:

- Delta measures directional exposure.
- Gamma measures spot convexity.
- Vega measures volatility sensitivity.
- Rho measures interest rate sensitivity.
- Theta measures sensitivity to elapsed time.

This expression assumes unscaled derivatives and consistent units.

The Greeks engine reports Vega and Rho per percentage point and Theta per calendar day.

Those reported values must therefore be converted or combined with appropriately scaled shocks.

The stress engine avoids reliance on this approximation by performing full revaluation.

## 13. Why Full Revaluation Matters

Greek-based approximations are local.

They are generally most accurate for sufficiently small changes around the initial market state.

For extreme scenarios:

- Delta may change significantly.
- Gamma may vary across spot levels.
- Vega may change with moneyness.
- Option time value may decline nonlinearly.
- Multiple risk factors may interact.

For example, a short call position may initially have a moderate Delta.

Following a large market rally, its Delta may approach one.

A risk estimate based only on the initial Delta could underestimate the resulting loss.

Full revaluation captures the changing theoretical price response.

It remains conditional on the validity of the underlying pricing model.

## 14. Hypothetical Crisis Scenarios

The engine includes ten predefined scenarios.

These scenarios are stylized hypothetical shocks.

They are not calibrated reproductions of actual historical financial crises.

| Scenario | Spot | Volatility | Rates | Days elapsed |
|---|---:|---:|---:|---:|
| Base Case | 0% | 0 pp | 0 bps | 0 |
| 2008 Financial Crisis Inspired | -40% | +40 pp | -200 bps | 0 |
| COVID-19 Crash Inspired | -30% | +50 pp | -100 bps | 0 |
| 2022 Rate Shock Inspired | -20% | +15 pp | +300 bps | 0 |
| Market Rally | +20% | -5 pp | +50 bps | 0 |
| Volatility Explosion | 0% | +40 pp | 0 bps | 0 |
| Flash Crash | -15% | +30 pp | 0 bps | 0 |
| Rate Hike | 0% | 0 pp | +200 bps | 0 |
| Rate Cut | 0% | 0 pp | -200 bps | 0 |
| Volatility Crush | 0% | -10 pp | 0 bps | 0 |

All predefined scenarios are instantaneous.

Time shocks can be introduced through custom stress scenarios.

## 15. Base Case

The base case applies no market shocks.

$$
S^{*}=S
$$

$$
\sigma^{*}=\sigma
$$

$$
r^{*}=r
$$

$$
T^{*}=T
$$

Therefore:

$$
V^{*}=V_0
$$

And:

$$
\boxed{
PnL_{\text{base}}=0
}
$$

This identity provides a fundamental consistency condition for deterministic stress testing.

A nonzero base-case PnL would indicate inconsistent valuation inputs or numerical implementation issues.

## 16. Financial Crisis Inspired Scenario

The 2008-inspired scenario combines:

- A 40% underlying price decline.
- A 40-percentage-point increase in volatility.
- A 200-basis-point reduction in interest rates.

The scenario illustrates the simultaneous occurrence of declining asset prices, increasing uncertainty and monetary easing.

Potential portfolio responses include:

- Losses on long underlying positions.
- Gains on certain long put positions.
- Losses on short-volatility positions.
- Nonlinear changes in option Delta and Gamma.

The actual portfolio response depends on its complete position structure.

This scenario is illustrative and does not reproduce the observed historical path of the 2008 financial crisis.

## 17. Pandemic Crash Inspired Scenario

The COVID-19-inspired scenario combines:

- A 30% underlying price decline.
- A 50-percentage-point volatility increase.
- A 100-basis-point rate reduction.

This scenario is designed to investigate the consequences of a sharp market decline combined with extreme implied volatility expansion.

A long-volatility portfolio may benefit from the volatility increase.

However, its final PnL also depends on directional exposure, option moneyness and interactions between risk factors.

The scenario does not include market liquidity deterioration, exchange closures or actual historical price trajectories.

## 18. Interest Rate Shock Inspired Scenario

The 2022-inspired scenario combines:

- A 20% underlying price decline.
- A 15-percentage-point volatility increase.
- A 300-basis-point interest rate increase.

Unlike the previous crisis-inspired scenarios, this scenario applies a positive interest rate shock.

It illustrates a market environment in which asset prices decline while interest rates increase.

The current engine captures direct Black-Scholes Rho effects.

It does not model:

- Bond portfolio duration.
- Yield curve twists.
- Credit spread widening.
- Funding liquidity deterioration.
- Bank balance sheet mismatches.

These would require additional financial instruments and risk factor models.

## 19. Volatility Explosion and Volatility Crush

The volatility explosion scenario increases implied volatility by 40 percentage points while holding other factors constant.

The volatility crush scenario decreases implied volatility by 10 percentage points.

For a standard European option under Black-Scholes:

$$
\frac{\partial V}{\partial\sigma}>0
$$

Consequently, a long individual European option benefits from a volatility increase, all else being equal.

A short individual European option experiences the opposite effect.

For a multi-leg portfolio:

$$
\nu_P=\sum_i q_i\nu_i
$$

The portfolio response depends on aggregate Vega and its variation across volatility levels.

Large volatility shocks may produce nonlinear effects that are not accurately represented by initial Vega alone.

## 20. Multiple Scenario Analysis

The function:

```python
run_scenario_analysis(
    legs,
    S=100,
    T=1,
    r=0.05,
    sigma=0.20
)
```

evaluates the current portfolio under every predefined scenario.

For each scenario, the engine:

1. Retrieves the scenario shock parameters.
2. Calls the stress testing function.
3. Calculates stressed portfolio value.
4. Calculates scenario PnL.
5. Converts shocks into readable financial units.
6. Records the scenario validation status.

The resulting DataFrame contains:

| Field | Description |
|---|---|
| Scenario | Scenario name |
| Spot Shock (%) | Relative underlying shock |
| Volatility Shock (pp) | Absolute volatility shock |
| Rate Shock (bps) | Interest rate shock |
| Days Elapsed | Calendar days |
| Stressed Value | Revalued portfolio |
| PnL | Change in portfolio value |
| Status | Validation status |

The scenario table allows direct comparison of portfolio behaviour under alternative market environments.

## 21. Invalid Scenario Handling

Some stress scenarios may be incompatible with the initial market parameters.

For example, an initial implied volatility of 5% combined with a negative 10-percentage-point volatility shock produces:

$$
\sigma^{*}=0.05-0.10=-0.05
$$

Negative volatility is not a valid Black-Scholes input.

The scenario analysis function catches ValueError exceptions.

Invalid scenarios receive:

```python
"Stressed Value": np.nan,
"PnL": np.nan,
"Status": str(error)
```

This preserves the scenario in the output table while clearly distinguishing invalid calculations from valid financial losses.

An invalid scenario must not be interpreted as a zero-loss scenario.

## 22. Two-Dimensional Stress Matrix

A stress matrix evaluates the portfolio across combinations of underlying price shocks and volatility shocks.

For each pair of shocks:

$$
M_{ij}
=
V(
S(1+\delta_{S,j}),
T^{*},
r^{*},
\sigma+\delta_{\sigma,i}
)
-
V_0
$$

Each matrix cell represents the portfolio PnL under one combined market scenario.

Interest rate shocks and elapsed time remain fixed across the matrix.

The matrix provides a systematic representation of portfolio exposure across alternative market states.

## 23. Default Stress Grid

The default underlying shock grid is:

```python
spot_shocks = np.linspace(
    -0.40, 0.40, 17
)
```

This produces 17 spot shocks from -40% to +40%, with increments of five percentage points.

The default volatility shock grid is:

```python
vol_shocks = np.linspace(
    -0.10, 0.40, 11
)
```

This produces 11 volatility shocks from -10 to +40 percentage points.

The total number of evaluated scenarios is:

$$
N_{\text{scenarios}}=17\times11
$$

$$
\boxed{
N_{\text{scenarios}}=187
}
$$

Some scenarios may be invalid depending on the initial volatility.

## 24. Stress Matrix Implementation

The engine evaluates every combination of volatility and spot shocks.

```python
for vol_shock in vol_shocks:

    for spot_shock in spot_shocks:

        try:

            result = stress_test(
                legs,
                S=S,
                T=T,
                r=r,
                sigma=sigma,
                spot_shock=spot_shock,
                vol_shock=vol_shock,
                rate_shock=rate_shock,
                days_elapsed=days_elapsed
            )

            pnl = result["PnL"]

        except ValueError:

            pnl = np.nan
```

Each observation is stored in a DataFrame containing:

- Spot Shock (%).
- Volatility Shock (pp).
- PnL.

The shock coordinates are rounded to eight decimal places to improve numerical consistency when constructing pivot tables.

## 25. Stress Matrix Visualization

The matrix can be transformed into a two-dimensional heatmap.

The horizontal axis represents spot shocks.

The vertical axis represents volatility shocks.

The cell value represents portfolio PnL.

The same data can be displayed as a three-dimensional surface:

$$
z=f(\delta_S,\delta_{\sigma})
$$

These visualizations help identify:

- Regions of significant losses.
- Profitable market configurations.
- Directional exposure.
- Volatility exposure.
- Nonlinear portfolio behaviour.
- Interactions between spot and volatility.

A stress PnL surface is distinct from an implied volatility surface.

The former displays portfolio value changes across hypothetical shocks.

The latter displays implied volatility across strikes and maturities.

## 26. Worst Scenario Identification

Within a finite stress grid, the worst valid scenario is:

$$
PnL_{\min}
=
\min_{i,j}M_{ij}
$$

The corresponding maximum observed stress loss is:

$$
L_{\max}
=
-\min_{i,j}M_{ij}
$$

This is the worst outcome among the evaluated valid scenarios.

It is not necessarily the maximum theoretically possible portfolio loss.

For example, a short call position has potentially unlimited loss as the underlying price increases.

A stress matrix limited to a 40% market rally cannot establish the maximum loss of such a position.

Grid resolution and scenario boundaries therefore influence the observed stress results.

## 27. Profit and Loss Attribution

The stress attribution engine separates the combined scenario PnL into individual risk factor effects and a residual interaction component.

Let the initial portfolio value be:

$$
V_0=V(S,T,r,\sigma)
$$

Define the combined stressed value:

$$
V_{\text{all}}
=
V(S^{*},T^{*},r^{*},\sigma^{*})
$$

The total stress PnL is:

$$
PnL_{\text{total}}
=
V_{\text{all}}-V_0
$$

The attribution methodology independently shocks each risk factor from the same initial market state.

It then measures the difference between combined PnL and the sum of individual contributions.

## 28. Spot Effect

The spot contribution is:

$$
\boxed{
PnL_S
=
V(S^{*},T,r,\sigma)-V_0
}
$$

Only the underlying price is shocked.

The contribution captures the complete theoretical spot response, including nonlinear effects.

For small shocks:

$$
PnL_S
\approx
\Delta_P\Delta S
+
\frac{1}{2}\Gamma_P(\Delta S)^2
$$

Unlike a pure Delta attribution, the engine's spot contribution incorporates the full nonlinear repricing effect.

## 29. Volatility Effect

The volatility contribution is:

$$
\boxed{
PnL_{\sigma}
=
V(S,T,r,\sigma^{*})-V_0
}
$$

Only implied volatility is shocked.

For small volatility changes:

$$
PnL_{\sigma}
\approx
\nu_P\Delta\sigma
$$

For larger changes, higher-order volatility sensitivities may become significant.

The full-revaluation contribution includes these nonlinear effects under the pricing model.

## 30. Interest Rate Effect

The interest rate contribution is:

$$
\boxed{
PnL_r
=
V(S,T,r^{*},\sigma)-V_0
}
$$

Only the interest rate is shocked.

For small changes:

$$
PnL_r
\approx
\rho_P\Delta r
$$

The contribution reflects changes in option theoretical value arising from the risk-free rate input.

It is not a complete measure of interest rate risk across a yield curve.

## 31. Time Decay Effect

The time contribution is:

$$
\boxed{
PnL_t
=
V(S,T^{*},r,\sigma)-V_0
}
$$

Only remaining maturity is changed.

For small elapsed time:

$$
PnL_t
\approx
\Theta_P\Delta t
$$

Time decay is generally nonlinear.

Its magnitude depends on option moneyness, volatility, remaining maturity and portfolio composition.

The engine captures the complete theoretical change in value over the selected elapsed time.

It does not explicitly incorporate financing cash flows during that period.

## 32. Nonlinear Interaction Effects

In a nonlinear pricing model, the sum of individually shocked PnL contributions does not necessarily equal the PnL generated by simultaneous shocks.

The interaction residual is:

$$
\boxed{
PnL_{\text{interaction}}
=
PnL_{\text{total}}
-
(PnL_S+PnL_{\sigma}+PnL_r+PnL_t)
}
$$

Therefore:

$$
\boxed{
PnL_{\text{total}}
=
PnL_S+
PnL_{\sigma}+
PnL_r+
PnL_t+
PnL_{\text{interaction}}
}
$$

The residual captures the joint effects that cannot be explained by adding isolated risk factor changes.

It is not necessarily a numerical pricing error.

It is an expected consequence of nonlinear dependence between risk factors.

## 33. Second-Order Cross Sensitivities

A multivariate Taylor expansion can explain the origin of interaction effects.

Let the vector of market factor changes be:

$$
\Delta\mathbf{x}
=
(\Delta S,\Delta\sigma,\Delta r,\Delta T)
$$

Then:

$$
\Delta V
\approx
\nabla V^{\top}\Delta\mathbf{x}
+
\frac{1}{2}
\Delta\mathbf{x}^{\top}
H_V
\Delta\mathbf{x}
$$

Where:

- The gradient contains first-order sensitivities.
- The Hessian contains second-order sensitivities.

The off-diagonal Hessian elements describe cross-factor sensitivities.

For example:

$$
\frac{\partial^2V}{\partial S\partial\sigma}
$$

measures the interaction between underlying price and volatility.

The stress attribution residual can contain these cross-factor effects as well as higher-order interactions.

## 34. Vanna

Vanna measures the sensitivity of Delta to volatility, or equivalently the sensitivity of unscaled Vega to the underlying price.

$$
\boxed{
\text{Vanna}
=
\frac{\partial^2V}
{\partial S\partial\sigma}
}
$$

A second-order approximation to the spot-volatility interaction is:

$$
PnL_{S,\sigma}
\approx
\text{Vanna}
\Delta S
\Delta\sigma
$$

Vanna is relevant when underlying prices and implied volatility move simultaneously.

For example, equity market declines are often accompanied by increasing implied volatility.

The current engine does not explicitly calculate Vanna.

However, full nonlinear revaluation can capture the associated interaction effects within the Black-Scholes model.

## 35. Volga and Other Higher-Order Sensitivities

Volga, also known as Vomma, measures the sensitivity of Vega to volatility.

$$
\text{Volga}
=
\frac{\partial^2V}{\partial\sigma^2}
$$

For a sufficiently small volatility shock:

$$
PnL_{\sigma}
\approx
\nu\Delta\sigma
+
\frac{1}{2}
\text{Volga}
(\Delta\sigma)^2
$$

Volga is a single-factor nonlinear sensitivity.

Its effect is therefore already included in the individually revalued volatility contribution.

It should not automatically be classified as a cross-factor interaction residual.

Other higher-order sensitivities include:

- Charm: changes in Delta with time.
- Veta: changes in Vega with time.
- Speed: changes in Gamma with spot.
- Cross-sensitivities between spot and rates.
- Cross-sensitivities between volatility and rates.

These sensitivities are not separately reported by the current stress engine.

## 36. Illustrative PnL Attribution Example

Suppose a hypothetical portfolio produces the following stress contributions:

| Risk factor | PnL contribution |
|---|---:|
| Spot Effect | -1,200 |
| Volatility Effect | +850 |
| Interest Rate Effect | +100 |
| Time Decay Effect | -150 |

The sum of individual contributions is:

$$
PnL_{\text{individual}}
=
-1200+850+100-150
$$

$$
PnL_{\text{individual}}=-400
$$

Suppose the actual combined full-revaluation PnL is:

$$
PnL_{\text{total}}=-550
$$

The interaction residual is:

$$
PnL_{\text{interaction}}
=
-550-(-400)
$$

$$
\boxed{
PnL_{\text{interaction}}=-150
}
$$

The combined stress produces an additional loss of 150 relative to the sum of isolated effects.

These figures are illustrative and are not presented as measured outputs from the current engine.

## 37. Attribution Implementation

The function defines four individual risk factor shocks.

```python
factors = {
    "Spot Effect": {
        "spot_shock": spot_shock
    },
    "Volatility Effect": {
        "vol_shock": vol_shock
    },
    "Interest Rate Effect": {
        "rate_shock": rate_shock
    },
    "Time Decay Effect": {
        "days_elapsed": days_elapsed
    }
}
```

Each risk factor is evaluated independently from the initial portfolio state.

The combined scenario is then evaluated separately.

The interaction residual is calculated using:

```python
interaction = (
    combined["PnL"] - individual_total
)
```

The function returns a DataFrame containing five attribution components.

The contributions reconcile to the combined scenario PnL by construction, subject to floating-point rounding.

## 38. Attribution Methodology Limitations

The engine uses independent one-factor revaluation from a common baseline.

This methodology has several advantages:

- Transparent interpretation.
- No arbitrary sequential shock ordering.
- Full nonlinear single-factor repricing.
- Explicit reconciliation residual.

However, it does not allocate the interaction residual among individual risk factors.

Alternative attribution methodologies include:

- Sequential revaluation.
- Taylor-based Greek attribution.
- Shapley value attribution.
- Integrated gradient attribution.

Sequential revaluation can depend on the order in which shocks are applied.

Shapley attribution can distribute interaction effects across factors by averaging marginal contributions over possible factor orderings.

These alternative methodologies are not currently implemented.

## 39. Waterfall Visualization

The attribution output can be represented as a waterfall chart.

Each bar represents an individual risk factor contribution.

Positive contributions increase portfolio value.

Negative contributions decrease portfolio value.

The interaction residual reconciles the isolated contributions with the combined scenario result.

The visualization supports identification of:

- Primary loss drivers.
- Offsetting exposures.
- Hedging benefits.
- Nonlinear joint effects.

The waterfall represents model-based attribution rather than realized trading desk PnL attribution.

## 40. Trading Applications

Stress testing can support several derivatives trading activities.

### Directional exposure analysis

Evaluate the impact of large underlying price movements.

### Volatility trading

Measure portfolio behaviour under volatility expansion and contraction.

### Gamma risk management

Investigate nonlinear exposure during extreme spot movements.

### Hedging assessment

Compare stressed portfolio values before and after introducing a hedge.

### Position sizing

Evaluate how increasing or reducing signed quantities changes scenario losses.

### Risk limit monitoring

Compare hypothetical stress losses with externally specified risk tolerances.

The engine provides analytical information rather than an automated trading or risk limit enforcement system.

## 41. Structuring Applications

Structured products may contain multiple derivative positions with nonlinear payoff profiles.

Stress testing can help investigate:

- Behaviour under adverse market conditions.
- Sensitivity to changes in volatility.
- Changes in protection effectiveness.
- Embedded option exposure.
- Interactions between market risk factors.

For example, a collar combines:

- A long underlying position.
- A long protective put.
- A short call.

Stress analysis can compare the collar with an unhedged underlying position.

The current engine supports European vanilla option combinations.

It does not price exotic structured products such as autocallables, barriers or path-dependent derivatives.

## 42. Risk Management Applications

Professional risk managers use stress testing alongside statistical risk measures.

Potential applications include:

- Portfolio vulnerability identification.
- Scenario-based risk limits.
- Hedging analysis.
- Concentration risk assessment.
- Management risk reporting.
- Model risk investigation.

The current engine provides a simplified single-underlying derivatives stress framework.

It does not represent a complete enterprise-wide stress testing platform.

## 43. Reverse Stress Testing

Conventional stress testing starts with a scenario and calculates the resulting loss.

Reverse stress testing starts with a critical loss threshold and searches for market conditions capable of producing that loss.

For example:

$$
V(\mathbf{x}^{*})-V_0\leq-L_{\text{critical}}
$$

A reverse stress optimization problem could be formulated as:

$$
\min_{\delta\mathbf{x}}
D(\delta\mathbf{x})
$$

Subject to:

$$
PnL(\delta\mathbf{x})
\leq
-L_{\text{critical}}
$$

Where D measures the severity or distance of the market shock.

Possible distance metrics include Euclidean distance or covariance-adjusted Mahalanobis distance.

The current stress matrix can support manual exploration of adverse regions.

Automated reverse stress optimization is a proposed future extension.

## 44. Regulatory Context

Stress testing is an important component of financial institution risk management and supervisory assessment.

Professional regulatory frameworks may incorporate:

- Market risk stress scenarios.
- Credit risk deterioration.
- Liquidity stress.
- Counterparty defaults.
- Macroeconomic scenarios.
- Capital adequacy assessment.
- Recovery planning.

The CN Quant Lab engine illustrates deterministic market risk stress testing at the portfolio level.

It does not implement supervisory stress testing methodologies, regulatory capital requirements or bank-wide solvency assessments.

## 45. Python Implementation: Core Function

```python
stress_test(
    legs,
    S=100,
    T=1,
    r=0.05,
    sigma=0.20,
    spot_shock=0.0,
    vol_shock=0.0,
    rate_shock=0.0,
    days_elapsed=0
)
```

The calculation sequence is:

1. Validate initial market parameters.
2. Validate the underlying price shock.
3. Validate elapsed time.
4. Calculate the stressed underlying price.
5. Calculate and validate stressed volatility.
6. Calculate the stressed interest rate.
7. Calculate remaining maturity.
8. Value the initial portfolio.
9. Revalue the stressed portfolio.
10. Calculate PnL and loss.
11. Return the stressed market state and valuation results.

## 46. Core Output Structure

The stress testing function returns:

```python
{
    "Initial Value": initial_value,
    "Stressed Value": stressed_value,
    "PnL": pnl,
    "Loss": -pnl,
    "Spot": shocked_S,
    "Volatility": shocked_sigma,
    "Interest Rate": shocked_r,
    "Remaining Maturity": shocked_T
}
```

This structure provides both the financial result and the exact stressed market parameters used to obtain it.

It supports transparent scenario interpretation and numerical reconciliation.

## 47. Python Implementation: Stress Matrix

```python
stress_matrix(
    legs,
    S=100,
    T=1,
    r=0.05,
    sigma=0.20,
    spot_shocks=None,
    vol_shocks=None,
    rate_shock=0.0,
    days_elapsed=0
)
```

The function supports custom spot and volatility shock arrays.

When custom arrays are not supplied, the default 187-scenario grid is used.

Invalid scenario PnL values are represented by NaN.

The function returns a long-format pandas DataFrame suitable for pivot tables, heatmaps and three-dimensional visualizations.

## 48. Python Implementation: Stress Attribution

```python
stress_attribution(
    legs,
    S=100,
    T=1,
    r=0.05,
    sigma=0.20,
    spot_shock=0.0,
    vol_shock=0.0,
    rate_shock=0.0,
    days_elapsed=0
)
```

The returned DataFrame contains:

| Risk Factor | PnL Contribution |
|---|---|
| Spot Effect | Isolated spot revaluation |
| Volatility Effect | Isolated volatility revaluation |
| Interest Rate Effect | Isolated rate revaluation |
| Time Decay Effect | Isolated maturity revaluation |
| Interaction Effects | Combined PnL minus isolated contributions |

The function requires four individual stress evaluations and one combined stress evaluation.

Unlike the predefined scenario table, the attribution function does not internally suppress invalid scenario exceptions.

## 49. Computational Complexity

Let L represent the number of portfolio instruments.

A single portfolio stress evaluation requires approximately:

$$
O(L)
$$

For N predefined scenarios:

$$
O(NL)
$$

For a stress matrix containing M spot shocks and K volatility shocks:

$$
O(MKL)
$$

The attribution calculation performs a fixed number of stress evaluations.

Its complexity is therefore approximately:

$$
O(L)
$$

The current stress matrix iterates over scenario combinations and repeatedly calculates the initial portfolio value.

Potential performance improvements include caching the initial portfolio valuation and vectorizing scenario calculations.

These optimizations are not part of the current stress matrix implementation.

## 50. Numerical Validation Framework

The standalone demonstration constructs a long straddle using:

```python
legs = build_strategy(
    "Long Straddle",
    100
)
```

Each position quantity is multiplied by 100.

The demonstration evaluates:

- Predefined crisis scenarios.
- The two-dimensional stress matrix.
- Individual risk factor attribution.
- Combined market shocks.

The project also includes automated engine tests.

Important mathematical consistency conditions include:

### Zero-shock identity

$$
PnL(0,0,0,0)=0
$$

### Loss convention

$$
Loss=-PnL
$$

### Linear underlying valuation

For a pure underlying position:

$$
PnL=qS\delta_S
$$

### Attribution reconciliation

$$
\sum_i PnL_i=PnL_{\text{combined}}
$$

### Expiration consistency

At zero remaining maturity, option values must equal their terminal payoffs.

These conditions describe the appropriate validation framework.

They should not be interpreted as a complete independent model validation certification.

## 51. Model Risk

Stress testing results depend on both scenario design and valuation assumptions.

Important sources of model risk include:

- Inappropriate shock magnitudes.
- Missing market risk factors.
- Constant-volatility assumptions.
- Simplified interest rate modelling.
- Unrealistic joint market scenarios.
- Incorrect instrument representation.
- Missing market liquidity effects.
- Inadequate scenario coverage.
- Numerical instability.

A stress scenario can reveal vulnerabilities within the modelled market state.

It cannot guarantee that all possible adverse market conditions have been identified.

## 52. Current Model Limitations

The current engine assumes:

- One underlying asset.
- European vanilla options.
- A common maturity.
- A constant interest rate within each scenario.
- A constant implied volatility across strikes and maturities within each scenario.
- No dividend payments.
- No transaction costs.
- No funding costs.
- No explicit liquidity costs.
- No dynamic portfolio rebalancing.
- No counterparty credit risk.

Additional limitations include:

- Predefined crisis scenarios are hypothetical.
- No scenario probabilities are estimated.
- No historical crisis calibration is performed.
- No stochastic volatility process is implemented.
- No dynamic volatility surface is shocked.
- No yield curve term structure is modelled.
- Interaction effects are not allocated to individual risk factors.
- Reverse stress testing is not automated.
- The finite stress grid does not establish global maximum losses.
- The engine does not calculate regulatory capital.

## 53. Further Research

### Historical crisis calibration

Construct stress scenarios from observed historical market movements.

### Multi-asset stress testing

Apply simultaneous shocks across correlated underlying assets.

### Volatility surface stress testing

Introduce independent shocks to:

- Volatility level.
- Skew.
- Smile curvature.
- Term structure.

### Interest rate curve stress testing

Implement parallel shifts, steepening, flattening and key-rate shocks.

### Higher-order Greeks

Explicitly calculate Vanna, Volga, Charm and other cross sensitivities.

### Shapley PnL attribution

Allocate nonlinear interaction effects across individual risk factors.

### Reverse stress optimization

Search for market scenarios producing predefined critical losses.

### Liquidity-adjusted stress testing

Include bid-ask spreads, liquidation costs and market impact.

### Dynamic stress testing

Simulate portfolio rebalancing and hedging under evolving adverse market conditions.

### Enterprise risk integration

Extend the framework to credit, funding, counterparty and liquidity risk.

These are proposed research extensions rather than currently implemented functionalities.

## 54. Academic References

- Hull, J. C. Risk Management and Financial Institutions.
- Hull, J. C. Options, Futures, and Other Derivatives.
- Jorion, P. (2007). Value at Risk: The New Benchmark for Managing Financial Risk. McGraw-Hill.
- McNeil, A. J., Frey, R. and Embrechts, P. (2015). Quantitative Risk Management: Concepts, Techniques and Tools. Princeton University Press.
- Glasserman, P. (2004). Monte Carlo Methods in Financial Engineering. Springer.
- Basel Committee on Banking Supervision (2018). Stress Testing Principles. Bank for International Settlements.
- Shapley, L. S. (1953). A Value for n-Person Games. Contributions to the Theory of Games II.

---

CN Quant Lab — Quantitative Methodology Series

Chapter 09 / 11
