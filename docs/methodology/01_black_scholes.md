
# 01 — Black-Scholes Option Pricing Engine

## 1. Overview

The Black-Scholes engine provides analytical valuation of European call and put options under a continuous-time, no-arbitrage framework.

Source: `engines/pricing/black_scholes.py`

The engine serves as a theoretical pricing benchmark for the Greeks, implied volatility, Monte Carlo valuation and dynamic hedging modules of CN Quant Lab.

## 2. Model Parameters

| Parameter | Symbol | Definition |
|---|---|---|
| Spot price | S | Current underlying asset price |
| Strike price | K | Contractual exercise price |
| Time to maturity | T | Remaining maturity in years |
| Risk-free rate | r | Annual continuously compounded rate |
| Volatility | σ | Annualized underlying volatility |

Interest rates and volatility are expressed as decimals.

## 3. Model Assumptions

- European exercise.
- No dividend payments.
- Constant volatility.
- Constant risk-free interest rate.
- Frictionless and liquid markets.
- Continuous trading and hedging.
- No arbitrage.
- Geometric Brownian Motion for the underlying asset.

## 4. Stochastic Dynamics

Under the physical probability measure, the underlying follows:

$$
dS_t = \mu S_t dt + \sigma S_t dW_t
$$

Where μ represents the expected return and W is a standard Brownian motion.

Under the risk-neutral measure Q:

$$
dS_t = rS_t dt + \sigma S_t dW_t^Q
$$

The terminal asset price is therefore:

$$
S_T=S_0\exp\left[\left(r-\frac{\sigma^2}{2}\right)T+\sigma\sqrt{T}Z\right]
$$

Where Z follows a standard normal distribution.

## 5. Derivation of the Black-Scholes PDE

Let V(S,t) represent the value of a derivative.

Applying Itô's lemma:

$$
dV=
\left(
\frac{\partial V}{\partial t}
+\mu S\frac{\partial V}{\partial S}
+\frac{1}{2}\sigma^2S^2\frac{\partial^2V}{\partial S^2}
\right)dt
+\sigma S\frac{\partial V}{\partial S}dW
$$

Construct a locally hedged portfolio:

$$
\Pi=V-\Delta S
$$

Choose the hedge ratio:

$$
\Delta=\frac{\partial V}{\partial S}
$$

With continuous self-financing rebalancing, the stochastic exposure is eliminated locally.

The no-arbitrage condition requires:

$$
dV-\Delta dS=r(V-\Delta S)dt
$$

Substituting the derivative dynamics gives the Black-Scholes partial differential equation:

$$
\boxed{
\frac{\partial V}{\partial t}
+\frac{1}{2}\sigma^2S^2\frac{\partial^2V}{\partial S^2}
+rS\frac{\partial V}{\partial S}
-rV=0
}
$$

The expected physical return μ disappears because the derivative can be replicated under the model assumptions.

## 6. Terminal Conditions

European call:

$$
C(S,T)=\max(S_T-K,0)
$$

European put:

$$
P(S,T)=\max(K-S_T,0)
$$

## 7. Risk-Neutral Valuation

The current derivative price is the discounted expected terminal payoff under the risk-neutral probability measure:

$$
V_0=e^{-rT}\mathbb{E}^{Q}[\Phi(S_T)]
$$

For a European call:

$$
C_0=e^{-rT}\mathbb{E}^{Q}[(S_T-K)^+]
$$

For a European put:

$$
P_0=e^{-rT}\mathbb{E}^{Q}[(K-S_T)^+]
$$

## 8. Analytical Pricing Formulas

Define:

$$
d_1=\frac{\ln(S/K)+(r+\sigma^2/2)T}{\sigma\sqrt{T}}
$$

$$
d_2=d_1-\sigma\sqrt{T}
$$

European call price:

$$
C=SN(d_1)-Ke^{-rT}N(d_2)
$$

European put price:

$$
P=Ke^{-rT}N(-d_2)-SN(-d_1)
$$

Where N(x) is the cumulative distribution function of the standard normal distribution.

## 9. Financial Interpretation

### Interpretation of N(d1)

For a non-dividend-paying asset, N(d1) is the delta of a European call option.

It also represents the probability of exercise under the stock-numeraire probability measure.

### Interpretation of N(d2)

N(d2) represents the risk-neutral probability that the European call expires in the money.

It is not necessarily the real-world probability of exercise.

### Interpretation of the discount factor

$$
e^{-rT}
$$

This factor converts a future cash flow into its present value using continuous compounding.

## 10. Python Implementation

The pricing engine uses:

- NumPy for logarithms, exponentials and square roots.
- SciPy for the standard normal cumulative distribution function.

The implementation follows this numerical sequence:

1. Validate spot, strike, maturity and volatility.
2. Calculate d1.
3. Calculate d2.
4. Evaluate the standard normal distribution.
5. Discount the strike price.
6. Apply the call or put pricing formula.
7. Return the theoretical option premium.

Core function:

```python
black_scholes(S, K, T, r, sigma, option_type="call")
```

The engine rejects non-positive spot prices, strike prices, maturities and volatilities.

Unsupported option types raise a ValueError.

## 11. Numerical Benchmark

Reference market parameters:

| Parameter | Value |
|---|---:|
| Spot price | 100 |
| Strike price | 100 |
| Maturity | 1 year |
| Risk-free rate | 5% |
| Volatility | 20% |

Intermediate results:

| Variable | Value |
|---|---:|
| d1 | 0.350000 |
| d2 | 0.150000 |
| N(d1) | 0.636831 |
| N(d2) | 0.559618 |
| Discount factor | 0.951229 |

Theoretical option prices:

| Instrument | Price |
|---|---:|
| European call | 10.450584 |
| European put | 5.573526 |

## 12. Put-Call Parity

For European options with identical strikes and maturities:

$$
C-P=S-Ke^{-rT}
$$

The relationship follows from the equivalence of two portfolios:

- Long call and short put.
- Long underlying and short zero-coupon bond with face value K.

Both portfolios generate the same terminal payoff:

$$
S_T-K
$$

Consequently, their present values must be identical under no arbitrage.

The standalone pricing demonstration verifies that the absolute parity error remains below the numerical tolerance of 1e-10.

## 13. Comparative Statics

| Parameter increases | Call value | Put value |
|---|---|---|
| Spot price | Increases | Decreases |
| Strike price | Decreases | Increases |
| Volatility | Increases | Increases |
| Risk-free rate | Increases | Decreases |
| Time to maturity | Generally increases | Not necessarily increasing |

Volatility increases the value of standard European options because their terminal payoff functions are convex.

## 14. Trading and Structuring Applications

The Black-Scholes model provides a foundation for:

- Theoretical option valuation.
- Relative-value analysis.
- Delta hedging.
- Implied volatility extraction.
- Options market-making analytics.
- Sensitivity analysis.
- Structured product valuation.
- Model benchmarking.
- Portfolio risk management.

In practice, traders frequently quote options in implied volatility rather than absolute premium.

Black-Scholes remains an important quoting convention even when more advanced models are required for risk management.

## 15. Numerical Validation

The CN Quant Lab pricing test suite includes checks of:

- Reference option prices.
- Put-call parity.
- Pricing monotonicity.
- Invalid parameter handling.
- Consistency with related quantitative engines.

Automated tests are executed through GitHub Actions in a Linux environment.

Code coverage measures execution of the configured source code. It does not independently establish mathematical correctness or production readiness.

## 16. Model Limitations

The model does not explicitly capture:

- Stochastic volatility.
- Volatility smiles and skews.
- Price jumps.
- Fat-tailed return distributions.
- Discrete hedging errors.
- Transaction costs.
- Liquidity constraints.
- Dividend payments.
- American-style early exercise.

The current pricing function requires strictly positive maturity and volatility. Exact expiry and zero-volatility boundary cases are not handled directly by this function.

The model is therefore used as a transparent analytical benchmark rather than a complete representation of real financial markets.

## 17. Further Research

Potential extensions include:

- Black-Scholes-Merton with continuous dividends.
- Black-76 for options on futures.
- Garman-Kohlhagen for FX options.
- Heston stochastic volatility.
- SABR volatility modelling.
- Merton jump-diffusion.
- Local volatility models.
- American option pricing using binomial trees.

## 18. Academic References

- Black, F. and Scholes, M. (1973). The Pricing of Options and Corporate Liabilities. Journal of Political Economy, 81(3), 637–654.
- Merton, R. C. (1973). Theory of Rational Option Pricing. Bell Journal of Economics and Management Science, 4(1), 141–183.
- Hull, J. C. Options, Futures, and Other Derivatives.
- Shreve, S. E. Stochastic Calculus for Finance II: Continuous-Time Models.

---

CN Quant Lab — Quantitative Methodology Series

Chapter 01 / 11
