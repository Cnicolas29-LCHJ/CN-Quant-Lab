
# 07 — Options Strategy Construction and Portfolio Risk Analytics

## 1. Overview

The Options Strategy Builder provides a quantitative framework for constructing, valuing and analyzing multi-leg European option strategies.

Source: `engines/trading/option_strategies.py`

The engine combines:

- Multi-leg portfolio construction.
- Black-Scholes option pricing.
- Analytical Greeks.
- Terminal payoff analysis.
- Profit and loss calculations.
- Exact piecewise linear risk analysis.
- Maximum profit and loss identification.
- Break-even calculations.
- Portfolio-level Greek aggregation.
- Custom strategy construction.

The current implementation supports 15 predefined strategies as well as custom combinations of calls, puts and underlying positions.

## 2. Financial Instrument Representation

Each portfolio leg is represented by a tuple:

```python
(instrument_type, strike, quantity)
```

For example:

```python
("call", 100, 1)
```

Represents one long call with strike 100.

```python
("put", 90, -1)
```

Represents one short put with strike 90.

The signed quantity determines the direction of the position:

- Positive quantity: long position.
- Negative quantity: short position.
- Absolute quantity: position size.

Underlying positions are represented using the instrument type `stock`.

The strike field is not economically relevant for an underlying position.

The engine uses unit-based positions rather than exchange-specific contract multipliers.

## 3. Mathematical Notation

Define:

- S: initial underlying price.
- S_T: underlying price at expiration.
- K: option strike.
- T: time to maturity.
- r: risk-free interest rate.
- sigma: annualized volatility.
- q: signed position quantity.
- D: signed initial strategy cost.

A positive initial cost represents a net debit.

A negative initial cost represents a net credit.

All strategy legs share the same underlying asset, maturity, interest rate and volatility parameter.

## 4. Elementary Payoff Functions

### Long call

$$
\Phi_C(S_T)=\max(S_T-K,0)
$$

### Long put

$$
\Phi_P(S_T)=\max(K-S_T,0)
$$

### Long underlying

$$
\Phi_S(S_T)=S_T
$$

For a signed position quantity:

$$
\Phi_i^{\text{signed}}(S_T)
=
q_i\Phi_i(S_T)
$$

Short positions reverse the corresponding long-position payoff.

## 5. Portfolio Payoff Aggregation

For a portfolio containing n instruments:

$$
\boxed{
\Phi_{\text{portfolio}}(S_T)
=
\sum_{i=1}^{n}q_i\Phi_i(S_T)
}
$$

The portfolio payoff is the sum of all individual signed instrument payoffs.

This linear aggregation allows the construction of complex strategies from elementary financial instruments.

The resulting terminal payoff is piecewise linear because vanilla option payoffs are piecewise linear functions of the terminal underlying price.

## 6. Initial Portfolio Valuation

Each option is valued using the Black-Scholes pricing engine.

For an option leg:

$$
V_i=V_{BS}(S,K_i,T,r,\sigma)
$$

For an underlying position:

$$
V_i=S
$$

The signed initial cost is:

$$
\boxed{
D=\sum_{i=1}^{n}q_iV_i
}
$$

A long option contributes a positive cost.

A short option contributes a negative cost, representing premium received.

For stock positions, the initial purchase or sale value is included in the strategy cost.

## 7. Terminal Profit and Loss

The engine defines terminal PnL as:

$$
\boxed{
PnL(S_T)=
\Phi_{\text{portfolio}}(S_T)-D
}
$$

The implementation explicitly excludes premium financing.

```python
pnl = total_payoff - initial_cost
```

This convention is common in simplified option strategy payoff diagrams.

A financing-adjusted terminal PnL could instead be defined as:

$$
PnL_{\text{financed}}(S_T)
=
\Phi_{\text{portfolio}}(S_T)-De^{rT}
$$

The financing-adjusted expression is not used by the current strategy engine.

This distinction is important when comparing results with the dynamic delta hedging engine, which explicitly models financing.

## 8. Strike Construction

The predefined strategy builder uses a relative strike width parameter.

Define:

$$
w=\text{width}
$$

The central strike is:

$$
K_0=S
$$

The lower and upper strikes are:

$$
K_L=S(1-w)
$$

$$
K_U=S(1+w)
$$

The outer strikes are:

$$
K_{LL}=S(1-2w)
$$

$$
K_{UU}=S(1+2w)
$$

The width parameter satisfies:

$$
0<w<0.5
$$

This restriction ensures positive outer strikes.

For a spot price of 100 and width of 10%:

| Strike | Value |
|---|---:|
| Lower outer strike | 80 |
| Lower strike | 90 |
| Central strike | 100 |
| Upper strike | 110 |
| Upper outer strike | 120 |

The strike construction is based on spot moneyness rather than forward moneyness or target option delta.

## 9. Strategy Universe

The engine implements the following 15 predefined strategies:

| Strategy | Market exposure | Principal objective |
|---|---|---|
| Long Call | Bullish | Upside participation |
| Long Put | Bearish | Downside participation |
| Bull Call Spread | Moderately bullish | Limited-risk directional exposure |
| Bear Put Spread | Moderately bearish | Limited-risk directional exposure |
| Long Straddle | Large movement | Long volatility exposure |
| Long Strangle | Large movement | Long volatility exposure |
| Long Butterfly | Range-bound | Profit near central strike |
| Iron Condor | Range-bound | Premium collection with defined risk |
| Covered Call | Moderately bullish | Income generation |
| Protective Put | Bullish with protection | Downside insurance |
| Collar | Protected directional exposure | Limit downside and upside |
| Bullish Risk Reversal | Bullish | Directional and skew exposure |
| Bearish Risk Reversal | Bearish | Directional and skew exposure |
| Short Straddle | Limited movement | Short volatility exposure |
| Short Strangle | Limited movement | Short volatility exposure |

These classifications describe typical economic motivations.

Actual exposures depend on market parameters, strike selection and time to maturity.

## 10. Long Call

### Construction

```python
[("call", S, 1)]
```

### Terminal PnL

$$
PnL=\max(S_T-K,0)-C
$$

### Break-even

$$
BE=K+C
$$

### Maximum profit

$$
\text{Maximum profit}=+\infty
$$

### Maximum loss

$$
\text{Maximum loss}=C
$$

### Typical Greek exposure

- Positive Delta.
- Positive Gamma.
- Positive Vega.
- Frequently negative Theta.

### Economic interpretation

The investor pays an initial premium to obtain asymmetric upside exposure.

The maximum loss is limited to the premium paid.

The potential profit increases without a theoretical upper bound as the underlying price increases.

## 11. Long Put

### Construction

```python
[("put", S, 1)]
```

### Terminal PnL

$$
PnL=\max(K-S_T,0)-P
$$

### Break-even

$$
BE=K-P
$$

### Maximum profit

$$
\text{Maximum profit}=K-P
$$

### Maximum loss

$$
\text{Maximum loss}=P
$$

### Typical Greek exposure

- Negative Delta.
- Positive Gamma.
- Positive Vega.
- Frequently negative Theta.

### Economic interpretation

The strategy benefits from a decline in the underlying asset price.

Unlike a long call, its potential profit is bounded because the underlying price cannot fall below zero.

## 12. Bull Call Spread

### Construction

```python
[
    ("call", lower, 1),
    ("call", upper, -1)
]
```

The investor purchases a lower-strike call and sells a higher-strike call.

### Net initial debit

$$
D=C(K_L)-C(K_U)
$$

### Terminal PnL

$$
PnL=
\max(S_T-K_L,0)
-
\max(S_T-K_U,0)
-D
$$

### Maximum profit

$$
\boxed{
\text{Maximum profit}=K_U-K_L-D
}
$$

### Maximum loss

$$
\text{Maximum loss}=D
$$

### Break-even

$$
BE=K_L+D
$$

### Economic interpretation

The strategy reduces the initial premium relative to purchasing the lower-strike call alone.

In exchange, the investor sacrifices upside participation above the upper strike.

The strategy is suitable for illustrating moderately bullish market exposure with defined terminal risk.

## 13. Bear Put Spread

### Construction

```python
[
    ("put", upper, 1),
    ("put", lower, -1)
]
```

### Net initial debit

$$
D=P(K_U)-P(K_L)
$$

### Terminal PnL

$$
PnL=
\max(K_U-S_T,0)
-
\max(K_L-S_T,0)
-D
$$

### Maximum profit

$$
\text{Maximum profit}=K_U-K_L-D
$$

### Maximum loss

$$
\text{Maximum loss}=D
$$

### Break-even

$$
BE=K_U-D
$$

### Economic interpretation

The strategy benefits from a moderate decline in the underlying asset.

Selling the lower-strike put reduces the initial cost but limits potential profit below that strike.

## 14. Long Straddle

### Construction

```python
[
    ("call", S, 1),
    ("put", S, 1)
]
```

Both options have the same strike and maturity.

### Initial cost

$$
D=C(K)+P(K)
$$

### Terminal PnL

$$
PnL=|S_T-K|-D
$$

### Break-even points

$$
BE_L=K-D
$$

$$
BE_U=K+D
$$

The lower break-even exists only if it is non-negative.

### Maximum profit

$$
\text{Maximum profit}=+\infty
$$

### Maximum loss

$$
\text{Maximum loss}=D
$$

### Typical Greek exposure

- Positive Gamma.
- Positive Vega.
- Frequently negative Theta.
- Delta dependent on moneyness and financing.

A spot at-the-money straddle is not necessarily exactly delta-neutral.

### Economic interpretation

The strategy benefits from sufficiently large underlying movements in either direction.

A large movement must compensate for the combined option premiums.

The strategy also has positive exposure to implied volatility before expiration.

## 15. Long Strangle

### Construction

```python
[
    ("put", lower, 1),
    ("call", upper, 1)
]
```

### Initial cost

$$
D=P(K_L)+C(K_U)
$$

### Terminal PnL

$$
PnL=
\max(K_L-S_T,0)
+
\max(S_T-K_U,0)
-D
$$

### Break-even points

$$
BE_L=K_L-D
$$

$$
BE_U=K_U+D
$$

Only non-negative break-even prices are economically relevant.

### Maximum profit

$$
\text{Maximum profit}=+\infty
$$

### Maximum loss

$$
\text{Maximum loss}=D
$$

### Economic interpretation

Compared with the central-strike straddle, the strangle generally requires a smaller initial premium under consistent pricing assumptions.

However, a larger underlying movement is generally required to reach profitability.

The strategy has positive Gamma and Vega exposure.

## 16. Long Butterfly

### Construction

```python
[
    ("call", lower, 1),
    ("call", S, -2),
    ("call", upper, 1)
]
```

The predefined strategy uses equally spaced strikes.

Define:

$$
W=K_0-K_L=K_U-K_0
$$

### Initial cost

$$
D=C(K_L)-2C(K_0)+C(K_U)
$$

### Terminal PnL

$$
PnL=
\max(S_T-K_L,0)
-
2\max(S_T-K_0,0)
+
\max(S_T-K_U,0)
-D
$$

### Maximum profit

$$
\text{Maximum profit}=W-D
$$

### Maximum loss

$$
\text{Maximum loss}=D
$$

### Break-even points

$$
BE_L=K_L+D
$$

$$
BE_U=K_U-D
$$

These formulas assume a conventional debit butterfly with a debit smaller than the strike width.

### Economic interpretation

The butterfly produces its maximum terminal payoff at the central strike.

The terminal payoff is zero outside the two outer strikes.

The strategy illustrates a limited-risk position benefiting from expiration near a target underlying price.

Its Greek exposures vary substantially with spot and maturity.

## 17. Iron Condor

### Construction

```python
[
    ("put", lower_outer, 1),
    ("put", lower, -1),
    ("call", upper, -1),
    ("call", upper_outer, 1)
]
```

The iron condor combines a short put spread and a short call spread.

Define the net premium received:

$$
Q=-D
$$

For a conventional credit iron condor:

$$
Q>0
$$

The two wing widths are equal in the predefined construction:

$$
W=K_L-K_{LL}=K_{UU}-K_U
$$

### Terminal PnL

$$
\begin{aligned}
PnL={}&
\max(K_{LL}-S_T,0)\\
&-\max(K_L-S_T,0)\\
&-\max(S_T-K_U,0)\\
&+\max(S_T-K_{UU},0)+Q
\end{aligned}
$$

### Maximum profit

$$
\text{Maximum profit}=Q
$$

### Maximum loss

$$
\text{Maximum loss}=W-Q
$$

### Break-even points

$$
BE_L=K_L-Q
$$

$$
BE_U=K_U+Q
$$

These conventional formulas assume the net credit lies between zero and the wing width.

The engine uses its general piecewise linear analysis rather than assuming these conditions.

### Economic interpretation

The strategy achieves its maximum terminal profit when the underlying expires between the two inner strikes.

The purchased outer options limit tail losses.

The strategy commonly exhibits negative Gamma and Vega near its central region, although these exposures vary with market conditions.

## 18. Covered Call

### Construction

```python
[
    ("stock", S, 1),
    ("call", upper, -1)
]
```

### Initial cost

$$
D=S_0-C(K_U)
$$

### Terminal PnL

$$
PnL=
S_T-\max(S_T-K_U,0)-D
$$

Equivalently:

$$
PnL=\min(S_T,K_U)-D
$$

### Maximum profit

$$
\text{Maximum profit}=K_U-D
$$

### Maximum loss

$$
\text{Maximum loss}=D
$$

### Break-even

$$
BE=D=S_0-C(K_U)
$$

### Economic interpretation

The investor holds the underlying and sells a call to collect premium.

The premium provides limited downside cushioning.

However, substantial downside exposure remains if the underlying asset falls.

The short call limits upside participation above its strike.

A covered call is not a capital-protected strategy.

## 19. Protective Put

### Construction

```python
[
    ("stock", S, 1),
    ("put", lower, 1)
]
```

### Initial cost

$$
D=S_0+P(K_L)
$$

### Terminal PnL

$$
PnL=
S_T+\max(K_L-S_T,0)-D
$$

Equivalently:

$$
PnL=\max(S_T,K_L)-D
$$

### Maximum profit

$$
\text{Maximum profit}=+\infty
$$

### Maximum loss

$$
\text{Maximum loss}=D-K_L
$$

### Break-even

$$
BE=D
$$

### Economic interpretation

The investor purchases downside insurance while retaining upside participation.

The put establishes a minimum terminal portfolio payoff equal to its strike.

The premium represents the cost of protection.

## 20. Collar

### Construction

```python
[
    ("stock", S, 1),
    ("put", lower, 1),
    ("call", upper, -1)
]
```

### Initial cost

$$
D=S_0+P(K_L)-C(K_U)
$$

### Terminal PnL

$$
PnL=
S_T+\max(K_L-S_T,0)
-\max(S_T-K_U,0)-D
$$

Equivalently:

$$
PnL=
\min(\max(S_T,K_L),K_U)-D
$$

### Maximum terminal PnL

$$
PnL_{\max}=K_U-D
$$

### Maximum loss

$$
\text{Maximum loss}
=
\max(0,D-K_L)
$$

### Break-even

If D lies between the lower and upper strikes:

$$
BE=D
$$

If the initial cost equals a terminal payoff plateau, an interval of break-even prices may exist.

### Economic interpretation

The purchased put protects the underlying position below the lower strike.

The sold call helps finance the protection but caps upside participation.

A zero-cost collar refers to a construction in which the option premiums approximately offset each other.

The predefined collar does not explicitly optimize strikes to achieve zero net option premium.

## 21. Bullish Risk Reversal

### Construction

```python
[
    ("put", lower, -1),
    ("call", upper, 1)
]
```

### Initial cost

$$
D=C(K_U)-P(K_L)
$$

The strategy may be established for a net debit or credit.

### Terminal PnL

$$
PnL=
\max(S_T-K_U,0)
-
\max(K_L-S_T,0)
-D
$$

### Maximum profit

$$
\text{Maximum profit}=+\infty
$$

### Maximum loss

$$
\text{Maximum loss}
=
\max(0,K_L+D)
$$

### Break-even

For a positive initial debit:

$$
BE=K_U+D
$$

For a negative initial cost:

$$
BE=K_L+D
$$

The latter root is relevant only when it is non-negative.

If the initial cost is zero, every terminal price between the two strikes produces zero PnL.

### Economic interpretation

The strategy combines upside participation with downside exposure from the short put.

It can also provide exposure to relative call and put implied volatility.

However, the current strategy engine uses a common volatility input for all legs and does not explicitly model strike-dependent volatility skew.

## 22. Bearish Risk Reversal

### Construction

```python
[
    ("put", lower, 1),
    ("call", upper, -1)
]
```

### Initial cost

$$
D=P(K_L)-C(K_U)
$$

### Terminal PnL

$$
PnL=
\max(K_L-S_T,0)
-
\max(S_T-K_U,0)
-D
$$

### Maximum terminal PnL

$$
PnL_{\max}=K_L-D
$$

### Maximum loss

$$
\text{Maximum loss}=+\infty
$$

### Break-even

For a positive initial debit:

$$
BE=K_L-D
$$

The root must be non-negative.

For a negative initial cost:

$$
BE=K_U-D
$$

If the initial cost is zero, the interval between the strikes produces zero PnL.

### Economic interpretation

The strategy benefits from downside movements but carries theoretically unlimited upside loss exposure due to the short call.

It is not a limited-risk bearish strategy.

## 23. Short Straddle

### Construction

```python
[
    ("call", S, -1),
    ("put", S, -1)
]
```

Define the total premium received:

$$
Q=C(K)+P(K)
$$

### Terminal PnL

$$
PnL=Q-|S_T-K|
$$

### Maximum profit

$$
\text{Maximum profit}=Q
$$

### Maximum loss

$$
\text{Maximum loss}=+\infty
$$

### Break-even points

$$
BE_L=K-Q
$$

$$
BE_U=K+Q
$$

The lower root exists only if it is non-negative.

### Typical Greek exposure

- Negative Gamma.
- Negative Vega.
- Frequently positive Theta.

### Economic interpretation

The strategy benefits from limited underlying movement and option time decay.

However, the short call creates theoretically unlimited upside loss exposure.

The short put also creates substantial downside exposure.

## 24. Short Strangle

### Construction

```python
[
    ("put", lower, -1),
    ("call", upper, -1)
]
```

### Premium received

$$
Q=P(K_L)+C(K_U)
$$

### Terminal PnL

$$
PnL=
Q-\max(K_L-S_T,0)
-\max(S_T-K_U,0)
$$

### Maximum profit

$$
\text{Maximum profit}=Q
$$

### Maximum loss

$$
\text{Maximum loss}=+\infty
$$

### Break-even points

$$
BE_L=K_L-Q
$$

$$
BE_U=K_U+Q
$$

Only non-negative break-even prices are economically relevant.

### Economic interpretation

The strategy retains the full premium when the underlying expires between the two strikes.

It generally receives less premium than a corresponding central-strike short straddle but provides a wider maximum-profit region.

The strategy remains exposed to substantial tail losses.

## 25. Portfolio Greek Aggregation

For a portfolio containing multiple derivative positions, sensitivities are additive.

### Delta

$$
\Delta_{\text{portfolio}}
=
\sum_iq_i\Delta_i
$$

### Gamma

$$
\Gamma_{\text{portfolio}}
=
\sum_iq_i\Gamma_i
$$

### Vega

$$
\nu_{\text{portfolio}}
=
\sum_iq_i\nu_i
$$

### Theta

$$
\Theta_{\text{portfolio}}
=
\sum_iq_i\Theta_i
$$

### Rho

$$
\rho_{\text{portfolio}}
=
\sum_iq_i\rho_i
$$

The aggregation assumes common market risk factors and consistent sensitivity units.

The implementation uses:

```python
for greek in total_greeks:
    total_greeks[greek] += (
        quantity * leg_greeks[greek]
    )
```

For the underlying asset:

$$
\Delta_S=1
$$

$$
\Gamma_S=\nu_S=\Theta_S=\rho_S=0
$$

These sensitivities refer to the current marked value of the underlying, excluding separate financing and dividend cash flows.

## 26. Greek Units

The strategy engine inherits the conventions of the Greeks engine.

| Greek | Reported unit |
|---|---|
| Delta | Price sensitivity per unit of spot |
| Gamma | Delta sensitivity per unit of spot |
| Vega | Price sensitivity per volatility percentage point |
| Theta | Price sensitivity per calendar day |
| Rho | Price sensitivity per interest rate percentage point |

These units must remain consistent when interpreting aggregate exposures.

For example, portfolio Vega equal to 0.80 implies an approximate price increase of 0.80 for a one-percentage-point increase in the common volatility input.

This is a local sensitivity approximation.

## 27. Portfolio PnL Approximation

For sufficiently small market movements:

$$
\begin{aligned}
\Delta V_{\text{portfolio}}
\approx{}&
\Delta_{\text{portfolio}}\Delta S\\
&+\frac{1}{2}\Gamma_{\text{portfolio}}(\Delta S)^2\\
&+\nu_{\text{portfolio}}\Delta\sigma_{\text{pp}}\\
&+\Theta_{\text{portfolio}}\Delta t_{\text{days}}\\
&+\rho_{\text{portfolio}}\Delta r_{\text{pp}}
\end{aligned}
$$

The reported Vega and Rho are expressed per percentage point.

The reported Theta is expressed per calendar day.

This approximation describes changes in the marked portfolio value.

It is distinct from the exact terminal payoff analysis.

Higher-order sensitivities and cross-factor interactions are omitted.

## 28. Visualization Grid

The engine constructs a terminal underlying price grid:

```python
spot_range = np.linspace(
    0, S * 2.5, n_points
)
```

The default number of observations is 501.

The visualization interval is:

$$
0\leq S_T\leq2.5S
$$

For a spot price of 100, the displayed terminal price range extends from zero to 250.

The engine evaluates the portfolio payoff and PnL at every grid observation.

The visualization range is finite.

However, maximum profit, maximum loss and break-even calculations are not restricted to this visualization interval.

## 29. Exact Piecewise Linear Analysis

A major feature of the engine is its analytical treatment of terminal strategy risk.

European vanilla option payoffs change slope only at their strike prices.

Consequently, a portfolio of vanilla options and underlying positions is piecewise linear.

Define the ordered set of breakpoints:

$$
\mathcal{K}
=
\{0,K_1,K_2,\ldots,K_n\}
$$

Duplicate strikes are removed.

Between two consecutive breakpoints:

$$
PnL(S_T)=a_jS_T+b_j
$$

The maximum or minimum of a linear function over a finite interval occurs at one or both endpoints.

Therefore, the engine can calculate terminal extrema by evaluating the portfolio at the breakpoints and analyzing the unbounded right-hand tail.

This avoids the approximation errors associated with estimating extrema from a finite plotting grid.

## 30. Terminal PnL Function

The engine defines an internal function:

```python
def terminal_pnl(spot):

    value = -initial_cost

    for kind, K, q in legs:

        if kind == "stock":
            value += q * spot

        elif kind == "call":
            value += q * max(spot - K, 0)

        else:
            value += q * max(K - spot, 0)

    return value
```

This function calculates the exact algebraic terminal PnL at a specified non-negative underlying price, subject to floating-point precision.

It is evaluated at every unique option strike and at zero.

## 31. Right-Tail Slope

Above the highest option strike:

- Every call is in-the-money.
- Every put has zero payoff.
- Underlying positions retain linear exposure.

The terminal PnL slope becomes:

$$
\boxed{
a_{\infty}
=
\sum_{i\in\text{stock}}q_i
+
\sum_{i\in\text{call}}q_i
}
$$

The implementation calculates:

```python
tail_slope = sum(
    q for kind, K, q in legs
    if kind in ("stock", "call")
)
```

Three cases are possible.

### Positive tail slope

$$
a_{\infty}>0
$$

Terminal PnL increases without an upper bound.

### Negative tail slope

$$
a_{\infty}<0
$$

Terminal losses increase without an upper bound.

### Zero tail slope

$$
a_{\infty}=0
$$

Terminal PnL remains constant above the highest strike.

This analysis identifies unlimited profit or loss independently of the plotting range.

## 32. Maximum Profit

The engine calculates:

```python
max_profit = (
    np.inf if tail_slope > 0
    else max(values)
)
```

Mathematically:

$$
PnL_{\max}
=
\begin{cases}
+\infty,&a_{\infty}>0\\
\max_{K_j\in\mathcal{K}}PnL(K_j),
&a_{\infty}\leq0
\end{cases}
$$

The returned field is named `max_profit`.

For a custom portfolio that is loss-making at every terminal price, this field may be negative.

It therefore represents maximum attainable terminal PnL rather than a profit amount necessarily bounded below by zero.

## 33. Maximum Loss

The engine calculates:

```python
max_loss = (
    np.inf if tail_slope < 0
    else max(0.0, -min(values))
)
```

Mathematically:

$$
L_{\max}
=
\begin{cases}
+\infty,&a_{\infty}<0\\
\max(0,-\min_j PnL(K_j)),
&a_{\infty}\geq0
\end{cases}
$$

Maximum loss is reported as a non-negative magnitude.

This convention differs from minimum PnL, which is a signed value.

## 34. Break-Even Calculation

A break-even price satisfies:

$$
PnL(S_T)=0
$$

Consider two consecutive breakpoints:

$$
x_1<x_2
$$

With corresponding PnL values:

$$
y_1=PnL(x_1)
$$

$$
y_2=PnL(x_2)
$$

If:

$$
y_1y_2<0
$$

The linear PnL function crosses zero between the two breakpoints.

The exact linear interpolation formula is:

$$
\boxed{
x^*
=
x_1-
\frac{y_1(x_2-x_1)}
{y_2-y_1}
}
$$

The implementation is:

```python
root = x1 - (
    y1 * (x2 - x1) / (y2 - y1)
)
```

Unlike interpolation applied to a nonlinear pricing function, this formula is exact in real arithmetic within a piecewise linear terminal payoff segment.

## 35. Break-Even Points Beyond the Plotting Range

Let the highest strike be:

$$
K_{\max}
$$

For terminal prices above that strike:

$$
PnL(S_T)
=
PnL(K_{\max})
+
a_{\infty}(S_T-K_{\max})
$$

If the tail slope is nonzero, the candidate root is:

$$
\boxed{
S_T^*
=
K_{\max}
-
\frac{PnL(K_{\max})}{a_{\infty}}
}
$$

The root is retained only if it lies above the highest breakpoint.

This allows the engine to identify break-even points beyond the displayed price grid.

## 36. Numerical Break-Even Conventions

The engine identifies near-zero breakpoint PnL values using:

```python
abs(y1) < 1e-10
```

The resulting break-even prices are rounded to eight decimal places, deduplicated and sorted.

```python
break_evens = sorted(set(
    round(x, 8) for x in break_evens
))
```

The rounding convention helps remove duplicate numerical roots.

However, the engine returns discrete break-even prices rather than complete zero-PnL intervals.

If a strategy has a flat segment with zero PnL, the entire segment is economically a break-even region.

The current implementation may return its endpoints without explicitly representing the complete interval.

## 37. Numerical Benchmark: Long Straddle

Consider:

| Parameter | Value |
|---|---:|
| Spot | 100 |
| Strike | 100 |
| Maturity | 1 year |
| Risk-free rate | 5% |
| Volatility | 20% |

Black-Scholes call premium:

$$
C=10.450584
$$

Black-Scholes put premium:

$$
P=5.573526
$$

Combined initial debit:

$$
D=C+P=16.024110
$$

The break-even points are:

$$
BE_L=83.975890
$$

$$
BE_U=116.024110
$$

Maximum loss:

$$
L_{\max}=16.024110
$$

Maximum profit:

$$
PnL_{\max}=+\infty
$$

Illustrative terminal outcomes:

| Terminal spot | Payoff | PnL |
|---:|---:|---:|
| 60 | 40 | 23.975890 |
| 80 | 20 | 3.975890 |
| 90 | 10 | -6.024110 |
| 100 | 0 | -16.024110 |
| 110 | 10 | -6.024110 |
| 120 | 20 | 3.975890 |
| 140 | 40 | 23.975890 |

These calculations exclude premium financing, consistent with the engine.

## 38. Numerical Benchmark: Bull Call Spread

With spot equal to 100 and width equal to 10%:

$$
K_L=90
$$

$$
K_U=110
$$

The maximum gross terminal payoff is:

$$
K_U-K_L=20
$$

The engine verifies:

```python
assert np.isclose(
    bull["max_profit"]
    + bull["initial_cost"],
    20.0
)
```

This confirms that the maximum net terminal PnL plus the initial strategy debit equals the maximum gross payoff.

## 39. Numerical Benchmark: Long Butterfly

With strikes equal to 90, 100 and 110:

$$
W=10
$$

The maximum gross terminal payoff is achieved at the central strike:

$$
\Phi_{\max}=10
$$

The engine verifies:

```python
assert np.isclose(
    butterfly["max_profit"]
    + butterfly["initial_cost"],
    10.0
)
```

This confirms consistency between the butterfly construction and the analytical terminal risk calculation.

## 40. Python Implementation

### Strategy construction

```python
build_strategy(
    strategy,
    S,
    width=0.10
)
```

The function returns the predefined instrument legs associated with the selected strategy.

Unknown strategy names raise a ValueError.

### Strategy analysis

```python
analyze_strategy(
    legs,
    S=100,
    T=1,
    r=0.05,
    sigma=0.20,
    n_points=501
)
```

The calculation sequence is:

1. Validate market parameters.
2. Construct the terminal price grid.
3. Initialize portfolio payoff and Greek accumulators.
4. Iterate through individual instruments.
5. Calculate each instrument's theoretical price.
6. Calculate individual Greeks.
7. Calculate signed terminal payoffs.
8. Aggregate signed initial costs.
9. Aggregate portfolio Greeks.
10. Calculate terminal portfolio PnL.
11. Identify unique payoff breakpoints.
12. Calculate exact PnL at each breakpoint.
13. Determine the right-tail slope.
14. Calculate maximum terminal PnL.
15. Calculate maximum loss.
16. Identify break-even prices.
17. Construct output DataFrames.
18. Return the complete strategy analysis.

## 41. Output Data Structure

The function returns:

```python
{
    "legs": df_legs,
    "payoff": df_payoff,
    "initial_cost": initial_cost,
    "max_profit": max_profit,
    "max_loss": max_loss,
    "break_evens": break_evens,
    "greeks": total_greeks
}
```

### Portfolio legs DataFrame

| Column | Description |
|---|---|
| Instrument | Call, put or underlying |
| Position | Long or short classification |
| Strike | Option strike |
| Quantity | Signed position quantity |
| Unit Price | Theoretical instrument price |
| Signed Cost | Quantity multiplied by unit price |
| Delta | Signed Delta contribution |
| Gamma | Signed Gamma contribution |
| Vega | Signed Vega contribution |
| Theta | Signed Theta contribution |
| Rho | Signed Rho contribution |

The strike is represented by NaN for underlying positions.

### Payoff DataFrame

| Column | Description |
|---|---|
| Spot | Hypothetical terminal underlying price |
| Payoff | Aggregate gross terminal payoff |
| PnL | Terminal payoff minus initial cost |

## 42. Custom Strategy Construction

The engine supports user-defined combinations of instruments.

For example:

```python
legs = [
    ("stock", 100, 2),
    ("put", 90, 2),
    ("call", 110, -1),
    ("call", 120, -1)
]
```

This portfolio combines:

- Two underlying units.
- Two protective puts.
- One short call at strike 110.
- One short call at strike 120.

The general piecewise linear algorithm analyzes the combined terminal payoff without requiring a dedicated predefined formula.

This provides flexibility for exploring alternative multi-leg structures.

All option legs nevertheless share the same maturity and volatility input.

## 43. Computational Complexity

Let:

- L denote the number of portfolio legs.
- N denote the number of visualization points.
- B denote the number of unique payoff breakpoints.

Vectorized payoff construction requires approximately:

$$
O(LN)
$$

Sorting the payoff breakpoints requires approximately:

$$
O(B\log B)
$$

Evaluating the portfolio at all breakpoints requires approximately:

$$
O(LB)
$$

The overall computational complexity is therefore approximately:

$$
O(LN+LB+B\log B)
$$

The principal memory requirement is:

$$
O(N+L+B)
$$

The current implementation is computationally efficient for small and medium-sized vanilla option portfolios.

## 44. Model Validation

The standalone demonstration analyzes eight representative predefined strategies:

- Bull Call Spread.
- Bear Put Spread.
- Long Straddle.
- Long Strangle.
- Long Butterfly.
- Iron Condor.
- Collar.
- Bullish Risk Reversal.

For each strategy, the demonstration checks that the generated payoff DataFrame contains finite numerical values.

```python
assert np.isfinite(
    result["payoff"].to_numpy()
).all()
```

Additional assertions verify:

- Maximum gross bull call spread payoff.
- Unlimited long straddle upside.
- Long straddle maximum loss.
- Maximum gross butterfly payoff.

These checks validate important mathematical and accounting relationships.

The separate automated test suite provides additional regression and numerical consistency checks.

## 45. Trading Desk Applications

The strategy engine illustrates several important derivatives trading activities.

### Directional trading

Bullish and bearish structures provide alternative ways to express market views.

### Volatility trading

Straddles and strangles provide exposure to volatility and convexity.

### Premium collection

Short option structures collect premiums while introducing nonlinear risk exposures.

### Portfolio protection

Protective puts and collars illustrate downside risk management.

### Structured payoff design

Combining multiple option legs allows the construction of customized terminal payoff profiles.

### Risk aggregation

Portfolio Greeks provide a simplified framework for identifying aggregate directional, convexity and volatility exposures.

### Scenario analysis

The strategy representation provides a foundation for the portfolio risk and stress testing engines.

## 46. Payoff Analysis versus Risk Analysis

A terminal payoff diagram describes the portfolio outcome at expiration for different underlying prices.

It does not fully describe the portfolio's risk before expiration.

Before maturity, option prices depend on:

- Current underlying price.
- Remaining maturity.
- Implied volatility.
- Interest rates.
- Dividend assumptions.
- Market liquidity.
- Financing conditions.

A strategy with limited terminal losses may still experience significant interim mark-to-market fluctuations.

Margin requirements and liquidity constraints can also affect the ability to maintain a position until expiration.

The current strategy engine should therefore be interpreted alongside the Greeks, portfolio risk and stress testing modules.

## 47. Model Limitations

The current implementation assumes:

- European-style options.
- A single underlying asset.
- A common expiration date.
- Constant interest rates.
- A common volatility input across all option legs.
- No dividend payments.
- No transaction costs.
- No bid-ask spreads.
- No premium financing in terminal PnL.
- No margin requirements.
- No early exercise.
- No execution or liquidity constraints.
- No exchange-specific contract multipliers.

Additional implementation limitations include:

- Zero-PnL intervals are not explicitly represented.
- The `max_profit` field may be negative for custom portfolios.
- Input validation does not comprehensively check every numerical parameter.
- A zero-quantity leg is classified as SHORT in the position label, although its numerical contribution is zero.
- The predefined strategies use spot-based strike widths rather than market-standard delta-based strike selection.

The use of a common volatility input means that the engine does not explicitly capture volatility smile or skew differences between individual legs.

The strategy engine is an educational quantitative research framework rather than an execution or investment recommendation system.

## 48. Further Research

### Volatility surface integration

Assign strike-specific and maturity-specific implied volatility to individual option legs.

### Multi-maturity strategies

Introduce calendar spreads and diagonal spreads.

### Delta-based strike selection

Construct strategies using target option deltas rather than fixed spot-relative strike widths.

### Portfolio financing

Incorporate premium financing, stock funding and dividend cash flows.

### Market data integration

Use observed option premiums and bid-ask quotes instead of exclusively theoretical prices.

### Margin modelling

Estimate capital requirements and return on margin.

### Probability of profit

Estimate the probability of positive terminal PnL under an explicitly specified probability measure.

### Expected strategy PnL

Calculate expected terminal outcomes under alternative market scenarios.

### Strategy optimization

Optimize strikes and quantities subject to risk, cost and Greek constraints.

### Higher-order Greeks

Introduce Vanna, Volga, Charm and other cross-factor sensitivities.

### Multi-asset structures

Extend the framework to basket options and correlated underlying assets.

These extensions represent future research opportunities rather than current engine functionality.

## 49. Academic References

- Hull, J. C. Options, Futures, and Other Derivatives.
- Natenberg, S. (2014). Option Volatility and Pricing: Advanced Trading Strategies and Techniques. McGraw-Hill.
- Taleb, N. N. (1997). Dynamic Hedging: Managing Vanilla and Exotic Options. Wiley.
- Gatheral, J. (2006). The Volatility Surface: A Practitioner's Guide. Wiley.
- McDonald, R. L. Derivatives Markets.
- Black, F. and Scholes, M. (1973). The Pricing of Options and Corporate Liabilities. Journal of Political Economy, 81(3), 637–654.

---

CN Quant Lab — Quantitative Methodology Series

Chapter 07 / 11
