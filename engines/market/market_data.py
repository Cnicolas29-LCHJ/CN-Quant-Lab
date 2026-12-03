
# CN Quant Lab
# Module 11 - Real Market Data

import numpy as np
import pandas as pd
import yfinance as yf


# MARKET UNIVERSE

MARKET_UNIVERSE = {
    "Apple": "AAPL",
    "Nvidia": "NVDA",
    "Microsoft": "MSFT",
    "S&P 500": "^GSPC",
    "Nasdaq 100": "^NDX",
    "EUR/USD": "EURUSD=X",
    "GBP/USD": "GBPUSD=X",
    "USD/JPY": "JPY=X",
    "Gold Futures": "GC=F",
    "WTI Crude Oil": "CL=F",
    "US 10Y Yield": "^TNX",
    "VIX": "^VIX",
    "Bitcoin": "BTC-USD"
}


# HISTORICAL MARKET DATA

def get_market_data(
    ticker,
    period="2y",
    interval="1d"
):

    asset = yf.Ticker(ticker)

    df = asset.history(
        period=period,
        interval=interval,
        auto_adjust=True
    )

    if df.empty:

        raise ValueError(
            f"No market data available for {ticker}"
        )

    df = df.sort_index()

    df = df[
        ~df.index.duplicated(keep="last")
    ]

    df = df.dropna(subset=["Close"])

    if df.empty:

        raise ValueError("No valid closing prices.")

    df["Returns"] = (
        df["Close"].pct_change()
    )

    # Log returns require positive prices

    positive_close = df["Close"].where(
        df["Close"] > 0
    )

    df["Log Returns"] = (
        np.log(positive_close).diff()
    )

    df["SMA 20"] = (
        df["Close"].rolling(20).mean()
    )

    df["SMA 50"] = (
        df["Close"].rolling(50).mean()
    )

    df["SMA 200"] = (
        df["Close"].rolling(200).mean()
    )

    df["Realized Volatility 20D"] = (
        df["Log Returns"]
        .rolling(20)
        .std()
        * np.sqrt(252)
    )

    df["Realized Volatility 60D"] = (
        df["Log Returns"]
        .rolling(60)
        .std()
        * np.sqrt(252)
    )

    df["Drawdown"] = (
        df["Close"]
        / df["Close"].cummax()
        - 1
    )

    return df


# MARKET STATISTICS

def market_statistics(
    df,
    risk_free_rate=0.0,
    trading_days=252
):

    returns = (
        df["Returns"]
        .replace([np.inf, -np.inf], np.nan)
        .dropna()
    )

    if len(returns) < 2:

        raise ValueError(
            "Insufficient market observations."
        )

    annual_return = (
        returns.mean() * trading_days
    )

    annual_volatility = (
        returns.std()
        * np.sqrt(trading_days)
    )

    sharpe = (
        (annual_return - risk_free_rate)
        / annual_volatility
        if annual_volatility > 0
        else np.nan
    )

    total_return = (
        df["Close"].iloc[-1]
        / df["Close"].iloc[0]
        - 1
    )

    return {
        "Last Price":
            float(df["Close"].iloc[-1]),

        "Daily Return":
            float(returns.iloc[-1]),

        "Total Return":
            float(total_return),

        "Annualized Arithmetic Return":
            float(annual_return),

        "Annualized Volatility":
            float(annual_volatility),

        "Sharpe Ratio":
            float(sharpe),

        "Maximum Drawdown":
            float(df["Drawdown"].min()),

        "Best Daily Return":
            float(returns.max()),

        "Worst Daily Return":
            float(returns.min()),

        "Observations":
            len(returns)
    }


# OPTIONS EXPIRATIONS

def get_option_expirations(ticker):

    asset = yf.Ticker(ticker)

    expirations = list(asset.options)

    if not expirations:

        raise ValueError(
            f"No options available for {ticker}"
        )

    return expirations


# OPTION CHAIN

def get_option_chain(
    ticker,
    expiration
):

    asset = yf.Ticker(ticker)

    chain = asset.option_chain(expiration)

    calls = chain.calls.copy()

    puts = chain.puts.copy()

    calls["Option Type"] = "call"

    puts["Option Type"] = "put"

    df = pd.concat(
        [calls, puts],
        ignore_index=True
    )

    df["Expiration"] = expiration

    valid_quotes = (
        (df["bid"] >= 0)
        & (df["ask"] > 0)
        & (df["ask"] >= df["bid"])
    )

    df["Mid Price"] = (
        (df["bid"] + df["ask"]) / 2
    ).where(valid_quotes)

    df["Bid Ask Spread"] = (
        df["ask"] - df["bid"]
    ).where(valid_quotes)

    df["Relative Spread"] = (
        df["Bid Ask Spread"]
        / df["Mid Price"]
    )

    df["Implied Volatility (%)"] = (
        df["impliedVolatility"] * 100
    )

    return df


# CORRELATION ANALYSIS

def market_correlation(
    tickers,
    period="1y"
):

    returns = {}

    for ticker in tickers:

        df = get_market_data(
            ticker,
            period=period
        )

        series = df["Returns"].copy()

        if series.index.tz is not None:

            series.index = (
                series.index.tz_localize(None)
            )

        series.index = (
            series.index.normalize()
        )

        returns[ticker] = series

    aligned_returns = (
        pd.DataFrame(returns)
        .dropna()
    )

    if len(aligned_returns) < 2:

        raise ValueError(
            "Insufficient overlapping observations."
        )

    return (
        aligned_returns,
        aligned_returns.corr()
    )


# HISTORICAL RETURNS FOR RISK ENGINE

def get_historical_returns(
    ticker,
    period="5y"
):

    df = get_market_data(
        ticker,
        period=period
    )

    returns = (
        df["Returns"]
        .replace([np.inf, -np.inf], np.nan)
        .dropna()
        .to_numpy()
    )

    if np.any(returns <= -1):

        raise ValueError(
            "Returns incompatible with GBM risk model."
        )

    return returns


# MODEL VALIDATION

if __name__ == "__main__":

    print("\n===== CN QUANT LAB =====")
    print("REAL MARKET DATA ENGINE")

    ticker = "AAPL"

    df = get_market_data(
        ticker,
        period="2y"
    )

    print("\n===== HISTORICAL DATA =====")

    print(
        df[
            [
                "Close",
                "Returns",
                "Realized Volatility 20D",
                "Drawdown"
            ]
        ].tail().round(4)
    )

    stats = market_statistics(df)

    print("\n===== MARKET STATISTICS =====")

    for name, value in stats.items():

        print(f"{name}: {value:.4f}")

    assert len(df) > 20

    assert df["Close"].notna().all()

    assert stats["Annualized Volatility"] >= 0

    assert stats["Maximum Drawdown"] <= 0

    print("\nMarket data validation tests: PASSED")

    # OPTIONAL OPTIONS DATA TEST

    try:

        expirations = get_option_expirations(
            ticker
        )

        print("\n===== OPTION EXPIRATIONS =====")

        print(expirations[:5])

        chain = get_option_chain(
            ticker,
            expirations[0]
        )

        print("\n===== OPTION CHAIN =====")

        print(
            chain[
                [
                    "Option Type",
                    "strike",
                    "bid",
                    "ask",
                    "Mid Price",
                    "impliedVolatility"
                ]
            ].head(10)
        )

        assert not chain.empty

        print(
            "\nOption chain validation tests: PASSED"
        )

    except Exception as error:

        print(
            "\nOption data unavailable:",
            error
        )
