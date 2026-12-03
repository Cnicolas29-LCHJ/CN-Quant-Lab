
# 06 — Dynamic Delta Hedging and Portfolio Replication

## 1. Overview

The dynamic delta hedging engine simulates the management of a short European option position through periodic trading in the underlying asset.

Source: `engines/trading/delta_hedging.py`

The engine combines:

- Black-Scholes option valuation.
- Analytical option Greeks.
- Stochastic asset price simulation.
- Dynamic portfolio replication.
- Discrete hedge rebalancing.
- Cash account management.
- Transaction cost modelling.
- Hedged and unhedged PnL analysis.
- Portfolio accounting validation.

The objective is to investigate the effectiveness and limitations of delta hedging under realistic discrete rebalancing constraints within a simplified financial market model.

## 2. Financial Motivation

An options trader who sells an option becomes exposed to changes in the underlying asset price.

For a short call position, an increase in the underlying price generally increases the value of the option liability.

For a short put position, a decrease in the underlying price generally increases the value of the option liability.

Delta hedging attempts to offset this first-order directional exposure by taking an appropriate position in the underlying asset.

The hedge must be adjusted dynamically because option delta changes with market conditions.

## 3. Option Delta

Delta measures the first-order sensitivity of an option price to the underlying asset price:

$$
\Delta=\frac{\partial V}{\partial S}
$$

For a European call:

$$
\Delta_C=N(d_1)
$$

For a European put:

$$
\Delta_P=N(d_1)-1
$$

Where:

$$
d_1=
\frac{\ln(S/K)+(r+\sigma^2/2)T}
{\sigma\sqrt{T}}
$$

A long call has positive delta.

A long put has negative delta.

Short option positions have the opposite delta exposure.

## 4. Construction of a Delta-Neutral Portfolio

Consider a portfolio containing:

- One short European option.
- h units of the underlying asset.
- A cash financing account B.

The portfolio value is:

$$
\Pi=hS+B-V
$$

Its instantaneous delta, holding the hedge quantity and cash account fixed, is:

$$
\Delta_{\Pi}=h-\Delta
$$

To eliminate first-order directional exposure:

$$
h-\Delta=0
$$

Therefore:

$$
\boxed{h=\Delta}
$$

The hedge quantity equals the delta of the corresponding long option.

### Short call example

If a call has delta equal to 0.636831, the trader holds approximately 0.636831 shares per unit of short option exposure.

### Short put example

If a put has delta equal to -0.363169, the trader holds approximately -0.363169 shares.

The negative quantity represents a short underlying position.

## 5. Contract Multipliers and Position Size

For n signed option contracts with contract multiplier M:

$$
\Delta_{\text{options}}=nM\Delta
$$

The corresponding underlying hedge is:

$$
h=-nM\Delta
$$

For example, consider 100 short call contracts, each representing 100 shares, with delta equal to 0.60.

The option position delta is:

$$
-100\times100\times0.60=-6000
$$

The required hedge is therefore a long position of 6,000 shares.

The current engine models a single unit of short option exposure rather than a full exchange-traded contract inventory.

## 6. Continuous-Time Replication

Under the risk-neutral measure, the underlying follows:

$$
dS=rSdt+\sigma SdW^Q
$$

Applying Ito's lemma to the option value:

$$
dV=
\frac{\partial V}{\partial t}dt
+
\frac{\partial V}{\partial S}dS
+
\frac{1}{2}
\frac{\partial^2V}{\partial S^2}
\sigma^2S^2dt
$$

Using Greek notation:

$$
dV=
\Theta dt+\Delta dS+
\frac{1}{2}\Gamma\sigma^2S^2dt
$$

A continuously rebalanced delta hedge eliminates the instantaneous stochastic component associated with the underlying price movement.

The Black-Scholes partial differential equation is:

$$
\Theta+
\frac{1}{2}\sigma^2S^2\Gamma
+rS\Delta-rV=0
$$

This equation establishes the theoretical relationship between option valuation, dynamic replication and financing.

Perfect replication requires the assumptions of the Black-Scholes framework, including continuous trading and absence of transaction costs.

## 7. Discrete-Time Hedging

Real financial markets do not permit perfectly continuous and costless hedge adjustments.

The engine divides the option lifetime into a finite number of time steps:

$$
\Delta t=\frac{T}{N}
$$

The hedge is adjusted periodically rather than continuously.

Between two rebalancing dates, the number of shares remains unchanged while option delta evolves.

The resulting residual exposure is:

$$
\Delta_{\text{net},i}
=
h_i-\Delta_i
$$

Discrete hedging therefore introduces replication error.

Increasing the rebalancing frequency generally reduces discretization risk under the assumed model, but it does not guarantee a smaller hedging error on every individual simulated path.

## 8. Underlying Asset Simulation

The engine uses the Monte Carlo path simulation function from the pricing engine.

The underlying evolves according to the exact GBM transition:

$$
S_{i+1}
=
S_i\exp\left[
\left(r-\frac{\sigma^2}{2}\right)\Delta t
+
\sigma\sqrt{\Delta t}Z_i
\right]
$$

Where:

$$
Z_i\sim\mathcal{N}(0,1)
$$

The simulation generates a risk-neutral underlying price trajectory.

The current hedging experiment uses a single simulated path per invocation.

The simulated trajectory is not a forecast of the future market price.

## 9. Initial Portfolio Construction

At inception, the trader sells one European option and receives the Black-Scholes premium:

$$
V_0=V_{BS}(S_0,K,T,r,\sigma)
$$

The initial hedge quantity is:

$$
h_0=\Delta_0
$$

The initial underlying position has value:

$$
h_0S_0
$$

Before transaction costs, the initial cash account is:

$$
B_0=V_0-h_0S_0
$$

Including initial hedge execution costs:

$$
B_0=
V_0-h_0S_0-TC_0
$$

The initial portfolio value becomes:

$$
\Pi_0=h_0S_0+B_0-V_0
$$

Therefore:

$$
\Pi_0=-TC_0
$$

In the absence of transaction costs, the initial portfolio has zero net value.

The initial option premium finances part or all of the hedge, depending on the option type and market parameters.

## 10. Initial Hedge Numerical Example

Consider the following market parameters:

| Parameter | Value |
|---|---:|
| Spot price | 100 |
| Strike price | 100 |
| Maturity | 1 year |
| Risk-free rate | 5% |
| Volatility | 20% |
| Option type | Call |
| Transaction cost rate | 0.10% |

The Black-Scholes call premium is:

$$
C_0=10.450584
$$

The initial call delta is:

$$
\Delta_0=0.636831
$$

The trader purchases approximately 0.636831 shares.

The initial hedge value is:

$$
h_0S_0=63.6831
$$

The initial transaction cost is approximately:

$$
TC_0=0.001\times63.6831
$$

$$
TC_0=0.063683
$$

The initial cash account is approximately:

$$
B_0=
10.450584-63.6831-0.063683
$$

$$
B_0=-53.2962
$$

The negative cash balance represents borrowing to finance the underlying hedge.

The initial net portfolio value is approximately -0.063683, corresponding to the initial execution cost.

## 11. Cash Account and Financing

Between hedge rebalancing dates, the cash account accrues interest at the risk-free rate.

$$
B_i^-=B_{i-1}e^{r\Delta t}
$$

A positive cash balance earns interest.

A negative cash balance accumulates financing expenses.

The model assumes identical borrowing and lending rates.

Real trading desks may face different funding rates, collateral requirements and financing spreads.

## 12. Hedge Rebalancing

At each eligible rebalancing date, the option is repriced using the current underlying price and remaining maturity.

The remaining maturity is:

$$
\tau_i=T-t_i
$$

The updated option delta is:

$$
\Delta_i=
\Delta(S_i,K,\tau_i,r,\sigma)
$$

The new target hedge is:

$$
h_i=\Delta_i
$$

The quantity traded is:

$$
\delta h_i=h_i-h_{i-1}
$$

The signed execution cash flow is:

$$
CF_i=-\delta h_iS_i
$$

Purchasing additional shares reduces the cash account.

Selling shares increases the cash account.

Including transaction costs:

$$
\boxed{
B_i=
B_{i-1}e^{r\Delta t}
-\delta h_iS_i
-TC_i
}
$$

The portfolio is self-financing in the sense that no additional external capital injections are introduced after inception.

Trading and transaction costs are financed through the existing cash account.

## 13. Rebalancing Frequency

The engine allows the user to select the number of simulation steps between hedge adjustments.

Let f denote the hedge frequency parameter.

The hedge is periodically adjusted every f simulation steps, subject to terminal settlement.

With 252 simulation steps over one year:

| Frequency parameter | Approximate hedge schedule |
|---:|---|
| 1 | Every trading step |
| 5 | Weekly |
| 21 | Monthly |
| 63 | Quarterly |

These calendar interpretations are approximate.

The simulation uses an equally spaced mathematical time grid rather than an actual exchange trading calendar.

A smaller frequency parameter means more frequent hedge adjustments.

## 14. Transaction Cost Model

The engine incorporates proportional execution costs.

For a trade involving a change in underlying position:

$$
TC_i=
\lambda|\delta h_i|S_i
$$

Where lambda is the proportional transaction cost rate.

For example, if the trader purchases 0.20 additional shares at a price of 105 with a transaction cost rate of 0.10%:

$$
TC_i=
0.001\times0.20\times105
$$

$$
TC_i=0.021
$$

Transaction costs are always non-negative.

They reduce the cash account and therefore reduce the portfolio's net PnL relative to an otherwise identical cost-free hedge.

The model includes proportional costs but does not explicitly model bid-ask dynamics, market impact or fixed execution fees.

## 15. Turnover

Turnover measures the cumulative absolute notional value of underlying transactions.

For a single trade:

$$
TO_i=|\delta h_i|S_i
$$

Cumulative turnover is:

$$
TO_{\text{cum}}
=
\sum_i|\delta h_i|S_i
$$

With a constant proportional transaction cost rate:

$$
TC_{\text{cum}}
=
\lambda TO_{\text{cum}}
$$

This relationship provides an important accounting consistency check.

The cumulative transaction cost measure is the sum of execution costs when incurred.

Its impact on terminal PnL may differ because earlier costs also affect subsequent cash account financing.

## 16. Gamma and Hedge Instability

Gamma measures the sensitivity of delta to the underlying price:

$$
\Gamma=
\frac{\partial\Delta}{\partial S}
=
\frac{\partial^2V}{\partial S^2}
$$

For a small underlying price movement:

$$
\Delta_{\text{new}}
\approx
\Delta_{\text{old}}
+\Gamma\Delta S
$$

A high-Gamma option requires larger hedge adjustments for a given underlying price movement.

For a short vanilla option, the portfolio has negative option Gamma.

The underlying hedge has zero Gamma.

Consequently, delta hedging does not eliminate the portfolio's Gamma exposure.

A short-Gamma trader generally needs to buy underlying after upward movements and sell underlying after downward movements.

This rebalancing pattern contributes to hedging losses when realized volatility is sufficiently high relative to the volatility embedded in the option premium.

## 17. Theta-Gamma Relationship

The Black-Scholes PDE establishes a relationship between Theta, Gamma and financing:

$$
\Theta+
\frac{1}{2}\sigma^2S^2\Gamma
+rS\Delta-rV=0
$$

Ignoring financing for intuition:

$$
\Theta\approx
-\frac{1}{2}\sigma^2S^2\Gamma
$$

For a long vanilla option:

- Gamma is positive.
- Theta is frequently negative.

For a short vanilla option:

- Gamma is negative.
- Theta is frequently positive.

The option seller receives compensation through the option premium and its time decay but remains exposed to adverse convexity effects.

The simplified relationship is not an exact identity when financing terms are material.

Theta is expressed per year in the PDE. The Greeks engine reports daily Theta, so unit conversion is required when using reported values.

## 18. Delta-Hedged PnL Approximation

For a small underlying price movement, a second-order option price approximation is:

$$
\Delta V
\approx
\Delta\Delta S
+
\frac{1}{2}\Gamma(\Delta S)^2
+
\Theta\Delta t
$$

A short option hedged with the corresponding long-option delta has approximate PnL before financing and transaction costs:

$$
\Delta\Pi
\approx
-\frac{1}{2}\Gamma(\Delta S)^2
-\Theta\Delta t
$$

Including the financing relationship and using the model volatility:

$$
\Delta\Pi-r\Pi\Delta t
\approx
\frac{1}{2}\Gamma
\left[
\sigma_{\text{model}}^2S^2\Delta t
-(\Delta S)^2
\right]
-TC
$$

Here Gamma refers to the corresponding long option.

This approximation provides the intuition that a delta-hedged short option benefits when realized quadratic price variation is below the variation implied by its pricing volatility, all else being equal.

It is a local approximation rather than the exact accounting equation used by the engine.

Large price movements, changing implied volatility, higher-order Greeks and transaction costs can materially affect realized PnL.

## 19. Realized versus Implied Volatility

An approximate local realized variance rate is:

$$
\sigma_{\text{realized}}^2
\approx
\frac{(\Delta S/S)^2}{\Delta t}
$$

Substituting into the previous approximation:

$$
\Delta\Pi-r\Pi\Delta t
\approx
\frac{1}{2}\Gamma S^2
\left(
\sigma_{\text{model}}^2
-\sigma_{\text{realized}}^2
\right)\Delta t
-TC
$$

This illustrates the economic relationship between delta-hedged option positions and volatility exposure.

However, the current simulation uses the same constant volatility parameter for both the underlying GBM process and Black-Scholes valuation.

It does not independently model realized volatility and implied volatility.

A separate realized-volatility parameter would be required to investigate systematic volatility mispricing within the simulation.

## 20. Hedged Portfolio PnL

At an intermediate observation date, the short option liability is marked to its current theoretical value.

The portfolio value is:

$$
\boxed{
PnL_{\text{hedged},i}
=
h_iS_i+B_i-V_i
}
$$

This expression combines:

- The market value of the underlying hedge.
- The accumulated cash account.
- The current option liability.

Transaction costs and financing are incorporated through the cash account.

The portfolio starts from zero net value before initial execution costs, so its subsequent net value represents the cumulative trading PnL under the model assumptions.

## 21. Unhedged Portfolio PnL

The unhedged benchmark consists of:

- One short European option.
- The initial option premium invested at the risk-free rate.
- No underlying hedge.

Its value at time t is:

$$
\boxed{
PnL_{\text{unhedged}}(t)
=
V_0e^{rt}-V_t
}
$$

The implementation calculates:

```python
unhedged_pnl = (
    premium * np.exp(r * time[i])
    - option_value
)
```

The unhedged benchmark isolates the economic outcome of selling the option without dynamically offsetting its directional exposure.

A larger unhedged profit on one particular path does not imply that hedging is ineffective.

Hedging aims to reduce exposure and PnL uncertainty rather than maximize profits on every realized trajectory.

## 22. Terminal Option Settlement

At maturity, the European option liability becomes its terminal payoff.

For a call:

$$
\Phi_C(S_T)=\max(S_T-K,0)
$$

For a put:

$$
\Phi_P(S_T)=\max(K-S_T,0)
$$

The engine closes the remaining underlying hedge and settles the option payoff.

The terminal cash balance incorporates:

- Accrued financing.
- Proceeds or costs from liquidating the hedge.
- Final execution costs.
- Settlement of the option liability.

The terminal portfolio PnL is represented by the remaining cash balance:

$$
PnL_{\text{hedged},T}=B_T
$$

After settlement:

$$
h_T=0
$$

$$
\Delta_{\text{net},T}=0
$$

The terminal zero delta represents the absence of an outstanding option and hedge position after settlement.

It should not be confused with the mathematical delta of an option immediately before expiry.

## 23. Numerical Hedging Example

A previously executed default simulation in CN Quant Lab produced the following results:

| Metric | Value |
|---|---:|
| Initial spot | 100.0000 |
| Final spot | 88.3759 |
| Hedged PnL | 0.0549 |
| Unhedged PnL | 10.9864 |
| Cumulative transaction costs | 0.6398 |
| Total turnover | 639.8219 |

The simulated call expired out-of-the-money.

The unhedged option seller retained the financed option premium because the terminal option payoff was zero.

The hedged portfolio produced a substantially smaller profit on this particular trajectory.

This is not evidence that the unhedged position is superior.

An unhedged short call retains potentially unlimited upside loss exposure.

The delta-hedged position attempts to reduce that directional risk.

The results are specific to the selected parameters, random seed and simulated trajectory.

## 24. Hedging Frequency versus Transaction Costs

More frequent hedge rebalancing generally reduces the time during which the portfolio carries residual directional exposure.

However, more frequent trading can increase transaction costs.

Less frequent rebalancing can reduce execution activity but may increase replication error.

The economic problem is therefore a trade-off between:

- Hedging accuracy.
- Residual market exposure.
- Execution costs.
- Financing costs.
- Operational constraints.

A simplified optimization objective could be:

$$
\min_f
\left[
\operatorname{Var}(PnL_f)
+
\eta\mathbb{E}[TC_f]
\right]
$$

Where eta represents a preference parameter with appropriate units for balancing PnL variance and expected transaction costs.

The current engine supports hedge frequency comparisons but does not solve this optimization problem.

## 25. Risk Reduction versus Profit Maximization

The primary objective of delta hedging is risk management.

A proper comparison between hedged and unhedged positions should consider the distribution of outcomes across multiple market scenarios.

Relevant metrics include:

- Mean terminal PnL.
- Terminal PnL standard deviation.
- Root mean squared replication error.
- Tail losses.
- Value at Risk.
- Expected Shortfall.
- Average transaction costs.
- Average turnover.

For N independent simulated hedging experiments, terminal PnL volatility can be estimated as:

$$
s_{\Pi}
=
\sqrt{
\frac{1}{N-1}
\sum_{j=1}^{N}
(\Pi_T^{(j)}-\overline{\Pi}_T)^2
}
$$

A possible risk reduction measure is:

$$
RR=
1-
\frac{
\operatorname{Var}(\Pi_{\text{hedged}})
}{
\operatorname{Var}(\Pi_{\text{unhedged}})
}
$$

This requires multiple independent simulations and a nonzero unhedged PnL variance.

The current core function returns a single-path hedging experiment.

Distributional hedging analysis would require repeated invocations or an extended multi-path engine.

## 26. Python Implementation

Core function:

```python
dynamic_delta_hedging(
    S=100,
    K=100,
    T=1,
    r=0.05,
    sigma=0.20,
    option_type="call",
    n_steps=252,
    hedge_frequency=1,
    transaction_cost=0.001,
    seed=42
)
```

The principal calculation sequence is:

1. Generate a simulated underlying price trajectory.
2. Calculate the initial option premium.
3. Calculate the initial option delta.
4. Establish the initial underlying hedge.
5. Initialize the financing account.
6. Apply initial transaction costs.
7. Update the remaining option maturity.
8. Accrue interest on the cash account.
9. Reprice the option.
10. Recalculate option delta.
11. Rebalance the hedge when required.
12. Update cash flows and transaction costs.
13. Calculate cumulative turnover.
14. Calculate hedged and unhedged PnL.
15. Liquidate the underlying hedge at maturity.
16. Settle the terminal option payoff.
17. Return the complete portfolio history.

The engine integrates the Black-Scholes, Greeks and Monte Carlo pricing modules.

## 27. Output Data Structure

The function returns a Pandas DataFrame containing:

| Column | Description |
|---|---|
| Time | Simulation time in years |
| Spot | Simulated underlying price |
| Option Price | Current option value or terminal payoff |
| Option Delta | Current long-option delta used for hedging |
| Shares Held | Underlying hedge quantity |
| Net Delta | Shares held minus option delta |
| Cash Account | Financing and execution cash balance |
| Hedged PnL | Net hedged portfolio value |
| Unhedged PnL | Financed short-option benchmark |
| Transaction Costs | Cumulative execution costs |
| Turnover | Cumulative absolute traded notional |

The data structure allows detailed inspection of portfolio evolution and accounting.

## 28. Interactive Visualizations

The application interface supports analysis of:

### Underlying price trajectory

Displays the simulated evolution of the underlying asset.

### Option delta and hedge quantity

Compares the theoretical hedge target with the actual underlying position.

### Net delta exposure

Illustrates residual directional exposure between hedge adjustments.

### Hedged versus unhedged PnL

Compares the economic evolution of the two portfolios.

### Transaction costs

Shows the accumulation of execution expenses.

### Hedge frequency comparison

Investigates the impact of alternative rebalancing schedules on the simulated portfolio.

These visualizations are intended for controlled numerical experimentation rather than live trading execution.

## 29. Portfolio Accounting Validation

The standalone demonstration includes explicit accounting assertions.

### Number of observations

```python
assert len(df) == 253
```

With 252 simulation steps, the DataFrame contains 253 observations, including the initial portfolio.

### Finite numerical values

```python
assert np.isfinite(df.to_numpy()).all()
```

The test verifies that the generated numerical output contains no NaN or infinite values in the default experiment.

### Terminal underlying liquidation

```python
assert abs(final["Shares Held"]) < 1e-10
```

The underlying hedge must be closed at maturity.

### Terminal net delta

```python
assert abs(final["Net Delta"]) < 1e-10
```

The settled portfolio must have no residual directional exposure.

### Terminal cash reconciliation

```python
assert np.isclose(
    final["Cash Account"],
    final["Hedged PnL"]
)
```

The final PnL must reconcile with the terminal cash balance.

These tests verify important accounting invariants.

They do not independently establish the economic accuracy of the model under all market conditions.

## 30. Trading Desk Applications

Dynamic delta hedging is relevant to:

- Equity derivatives trading.
- FX options trading.
- Commodity derivatives trading.
- Options market making.
- Structured product risk management.
- Volatility trading.
- Portfolio risk management.

Professional trading desks frequently manage aggregate portfolio delta rather than hedging each individual option independently.

For a portfolio of option positions:

$$
\Delta_{\text{portfolio}}
=
\sum_{j=1}^{n}q_jM_j\Delta_j
$$

The aggregate underlying hedge is:

$$
h=-\Delta_{\text{portfolio}}
$$

Portfolio netting can reduce unnecessary trading and transaction costs.

The current engine focuses on a single short vanilla option.

## 31. Residual Risk Exposures

Delta hedging does not eliminate all financial risks.

### Gamma risk

Exposure to nonlinear underlying price movements.

### Vega risk

Exposure to changes in implied volatility.

### Theta risk

Exposure to the passage of time.

### Rho risk

Exposure to interest rate changes.

### Jump risk

Exposure to discontinuous underlying price movements.

### Liquidity risk

Difficulty executing hedge transactions at theoretical market prices.

### Funding risk

Exposure to changes in borrowing and lending costs.

### Model risk

Exposure to inaccurate assumptions, parameter estimates or valuation models.

The current engine primarily investigates directional hedging, discrete replication and proportional transaction costs.

It does not explicitly simulate all these residual risk factors.

## 32. Model Limitations

The current implementation assumes:

- Geometric Brownian Motion.
- Constant volatility.
- Constant interest rates.
- No dividend payments.
- European exercise.
- Fractional underlying positions.
- Proportional transaction costs.
- Identical borrowing and lending rates.
- No external funding constraints.
- No market impact.
- No execution delays.
- No price jumps.
- No stochastic volatility.
- No margin requirements.
- No short-selling restrictions.
- A single simulated trajectory per invocation.

The same volatility parameter is used for simulation and valuation.

The engine therefore represents a controlled Black-Scholes replication experiment rather than a complete production trading desk simulation.

## 33. Further Research

### Multi-path hedging analysis

Generate thousands of independent hedging experiments to estimate terminal PnL distributions.

### Independent implied and realized volatility

Separate the volatility used for option valuation from the volatility driving the underlying process.

### Delta-Gamma hedging

Introduce additional options to reduce second-order underlying price exposure.

### Delta-Vega hedging

Introduce additional derivatives to reduce volatility exposure.

### No-trade bands

Rebalance only when residual delta exceeds a specified threshold.

### Adaptive hedge frequency

Adjust hedge frequency according to Gamma, volatility, liquidity or transaction costs.

### Stochastic volatility

Introduce models such as Heston to investigate volatility dynamics and residual hedging risks.

### Jump-diffusion

Introduce discontinuous price movements to investigate gap risk.

### Advanced execution models

Incorporate bid-ask spreads, slippage, market impact and asymmetric funding costs.

### Portfolio-level hedging

Extend the engine to multiple option positions, contract multipliers and aggregate risk exposures.

These extensions are proposed research directions rather than current engine functionality.

## 34. Academic References

- Black, F. and Scholes, M. (1973). The Pricing of Options and Corporate Liabilities. Journal of Political Economy, 81(3), 637–654.
- Merton, R. C. (1973). Theory of Rational Option Pricing. Bell Journal of Economics and Management Science, 4(1), 141–183.
- Leland, H. E. (1985). Option Pricing and Replication with Transactions Costs. Journal of Finance, 40(5), 1283–1301.
- Whalley, A. E. and Wilmott, P. (1997). An Asymptotic Analysis of an Optimal Hedging Model for Option Pricing with Transaction Costs. Mathematical Finance, 7(3), 307–324.
- Glasserman, P. (2004). Monte Carlo Methods in Financial Engineering. Springer.
- Shreve, S. E. (2004). Stochastic Calculus for Finance II: Continuous-Time Models. Springer.
- Hull, J. C. Options, Futures, and Other Derivatives.

---

CN Quant Lab — Quantitative Methodology Series

Chapter 06 / 11
