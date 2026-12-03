# CN Quant Lab

[![Build](https://github.com/Cnicolas29-LCHJ/CN-Quant-Lab/actions/workflows/ci.yml/badge.svg)](https://github.com/Cnicolas29-LCHJ/CN-Quant-Lab/actions/workflows/ci.yml)
![Tests](https://img.shields.io/badge/tests-1263%20passed-brightgreen)
![Coverage](https://img.shields.io/badge/engine%20coverage-100%25-brightgreen)
![Python](https://img.shields.io/badge/Python-3.14-blue)
![Streamlit](https://img.shields.io/badge/Framework-Streamlit-red)
![Version](https://img.shields.io/badge/Version-1.0-purple)

## Live Application

[![Launch CN Quant Lab](https://img.shields.io/badge/Launch-CN%20Quant%20Lab-orange?style=for-the-badge)](https://cn-quant-lab.streamlit.app)

Explore the interactive quantitative finance terminal directly
from your browser. No local installation required.

### Quantitative Finance & Financial Markets Analytics Terminal

**Python | Quantitative Finance | Derivatives Pricing | Risk Management | Trading Strategies**

CN Quant Lab is an interactive quantitative finance research platform designed to explore derivatives pricing, financial risk modelling, dynamic hedging and systematic trading strategies through a modular Python architecture and a Bloomberg-inspired interface.

## Key Project Metrics

| Metric | Result |
|---|---:|
| Financial engines | 11 |
| Interactive modules | 12 |
| Automated tests passed | 1,263 |
| Engine statement coverage | 100% |
| Engine branch coverage | 100% |
| Option strategies | 15 |

## Core Financial Modules

| Module | Methodology |
|---|---|
| Black-Scholes Pricing | European call and put valuation, no-arbitrage relationships |
| Greeks Analytics | Delta, Gamma, Vega, Theta and Rho |
| Monte Carlo Simulation | Geometric Brownian Motion, stochastic pricing and confidence intervals |
| Implied Volatility | Brent numerical root-finding algorithm |
| Volatility Surface | Synthetic volatility smiles, skew and term structure |
| Dynamic Delta Hedging | Discrete rebalancing, transaction costs and hedge P&L |
| Option Strategies | Multi-leg derivatives strategies, payoff and risk analytics |
| Portfolio Risk | Parametric, historical and Monte Carlo VaR and Expected Shortfall |
| Stress Testing | Scenario revaluation, sensitivity matrices and risk attribution |
| Market Data | Historical prices, option chains, correlations and realized volatility |
| Historical Backtesting | Systematic signals, transaction costs and performance analytics |

## Technical Architecture

The project separates financial modelling, market data processing, risk analytics and user interface components.

```text
CN-Quant-Lab/
├── app.py
├── assets/
├── components/
├── engines/
│   ├── pricing/
│   ├── trading/
│   ├── risk/
│   └── market/
├── views/
├── tests/
├── docs/
├── .streamlit/
├── .coveragerc
├── requirements.txt
└── requirements-dev.txt
```

## Technology Stack

- Python
- NumPy
- Pandas
- SciPy
- Plotly
- Matplotlib
- Streamlit
- Yahoo Finance via yfinance
- Pytest and Coverage.py

## Installation

The project was developed and tested using Python 3.14.10.

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

## Launch the Terminal

```bash
python -m streamlit run app.py
```

## Automated Testing

```bash
python -m pip install -r requirements-dev.txt
python -m pytest tests -q
```

Generate a detailed coverage report:

```bash
python -m pytest tests -q --cov=engines --cov-branch --cov-report=term-missing --cov-report=html
```

The financial engine test suite achieved 1,263 passing tests and 100% statement and branch coverage under the configured coverage scope.

Validation includes numerical consistency, pricing relationships, finite-difference sensitivities, stochastic reproducibility, portfolio accounting, risk factor attribution and backtesting integrity.

## Terminal Showcase

### Global Market Monitor
![Market Monitor](docs/screenshots/01_market_monitor.png)

### Black-Scholes Option Valuation
![Option Valuation](docs/screenshots/02_option_pricing.png)

### Implied Volatility Surface
![Volatility Surface](docs/screenshots/03_volatility_surface.png)

### Dynamic Delta Hedging
![Delta Hedging](docs/screenshots/04_delta_hedging.png)

### Portfolio Risk Analytics
![Portfolio Risk](docs/screenshots/05_portfolio_risk.png)

### Systematic Trading & Historical Backtesting
![Backtesting](docs/screenshots/06_backtesting.png)


## Scientific Documentation

CN Quant Lab includes an extensive scientific
methodology covering all eleven quantitative engines.

The documentation contains mathematical derivations,
financial theory, numerical methods, implementation
details, validation procedures and model limitations.

**11 scientific chapters | 15,000+ lines of documentation**

[Explore the Scientific Methodology](docs/methodology/README.md)


## Model Limitations

- Black-Scholes assumes constant volatility and interest rates, with no dividends in the current implementation.
- Monte Carlo simulations rely on Geometric Brownian Motion.
- Synthetic volatility surfaces are illustrative and are not guaranteed to be arbitrage-free.
- VaR and Expected Shortfall estimates depend on modelling assumptions and historical observations.
- Stress scenarios are hypothetical rather than historically calibrated.
- Historical backtests simplify market execution and do not guarantee future performance.
- Market data availability and timeliness depend on the external provider.
- Code coverage excludes standalone demonstration blocks and does not constitute independent model certification.

## Project Objectives

CN Quant Lab was developed as an educational and quantitative research project to connect financial theory with numerical implementation, derivatives analytics, trading strategies and financial risk management.

The project is intended for research and educational purposes, not production trading or investment recommendations.

## Author

**Charlotte Nicolas**

Advanced Master in Financial Markets  
Solvay Brussels School of Economics and Management

Research interests: Derivatives Pricing, Quantitative Finance, Global Markets, Trading, Structuring and Risk Management.