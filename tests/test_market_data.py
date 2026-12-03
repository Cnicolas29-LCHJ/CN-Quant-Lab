
import numpy as np
import pandas as pd
import pytest

from types import SimpleNamespace
from unittest.mock import Mock

from engines.market import market_data as md


# ==========================================
# SYNTHETIC MARKET DATA FIXTURES
# ==========================================

@pytest.fixture
def raw_prices():

    rng = np.random.default_rng(42)

    dates = pd.bdate_range(
        "2025-01-01",
        periods=260
    )

    returns = rng.normal(
        0.0004, 0.012, len(dates)
    )

    close = 100 * np.exp(
        np.cumsum(returns)
    )

    return pd.DataFrame({
        "Open": close * 0.998,
        "High": close * 1.01,
        "Low": close * 0.99,
        "Close": close,
        "Volume": 1_000_000
    }, index=dates)


@pytest.fixture
def mock_ticker(monkeypatch, raw_prices):

    asset = Mock()

    asset.history.return_value = raw_prices.copy()

    asset.options = (
        "2027-01-15",
        "2027-03-19"
    )

    factory = Mock(return_value=asset)

    monkeypatch.setattr(
        md.yf, "Ticker", factory
    )

    return asset, factory


@pytest.fixture
def market_df(mock_ticker):

    return md.get_market_data("AAPL")


# ==========================================
# MARKET UNIVERSE
# ==========================================

def test_market_universe():

    assert md.MARKET_UNIVERSE["Apple"] == "AAPL"
    assert md.MARKET_UNIVERSE["S&P 500"] == "^GSPC"
    assert md.MARKET_UNIVERSE["EUR/USD"] == "EURUSD=X"
    assert md.MARKET_UNIVERSE["Bitcoin"] == "BTC-USD"


def test_unique_market_tickers():

    tickers = list(
        md.MARKET_UNIVERSE.values()
    )

    assert len(tickers) == len(set(tickers))


# ==========================================
# HISTORICAL DATA RETRIEVAL
# ==========================================

def test_market_data_api_parameters(mock_ticker):

    asset, factory = mock_ticker

    md.get_market_data(
        "AAPL",
        period="5y",
        interval="1d"
    )

    factory.assert_called_once_with("AAPL")

    asset.history.assert_called_once_with(
        period="5y",
        interval="1d",
        auto_adjust=True
    )


def test_market_data_dimensions(market_df):

    assert len(market_df) == 260


def test_market_data_columns(market_df):

    expected = {
        "Open",
        "High",
        "Low",
        "Close",
        "Volume",
        "Returns",
        "Log Returns",
        "SMA 20",
        "SMA 50",
        "SMA 200",
        "Realized Volatility 20D",
        "Realized Volatility 60D",
        "Drawdown"
    }

    assert expected.issubset(
        market_df.columns
    )


def test_market_data_original_prices(
    market_df, raw_prices
):

    np.testing.assert_allclose(
        market_df["Close"],
        raw_prices["Close"]
    )


def test_market_data_sorted_index(mock_ticker):

    asset, _ = mock_ticker

    asset.history.return_value = (
        asset.history.return_value.iloc[::-1]
    )

    result = md.get_market_data("AAPL")

    assert result.index.is_monotonic_increasing


def test_market_data_duplicate_timestamps(
    mock_ticker
):

    asset, _ = mock_ticker

    original = asset.history.return_value

    duplicate = original.iloc[[0]].copy()

    duplicate["Close"] = 150.0

    asset.history.return_value = pd.concat([
        original,
        duplicate
    ])

    result = md.get_market_data("AAPL")

    assert result.index.is_unique
    assert len(result) == len(original)

    assert result["Close"].iloc[0] == 150.0


def test_market_data_missing_close(mock_ticker):

    asset, _ = mock_ticker

    raw = asset.history.return_value.copy()

    raw.iloc[5, raw.columns.get_loc("Close")] = np.nan

    asset.history.return_value = raw

    result = md.get_market_data("AAPL")

    assert result["Close"].notna().all()
    assert len(result) == 259


def test_market_data_empty_response(mock_ticker):

    asset, _ = mock_ticker

    asset.history.return_value = pd.DataFrame()

    with pytest.raises(
        ValueError,
        match="No market data available"
    ):

        md.get_market_data("INVALID")


def test_market_data_all_missing_prices(mock_ticker):

    asset, _ = mock_ticker

    raw = asset.history.return_value.copy()

    raw["Close"] = np.nan

    asset.history.return_value = raw

    with pytest.raises(
        ValueError,
        match="No valid closing prices"
    ):

        md.get_market_data("AAPL")


def test_market_data_api_failure(mock_ticker):

    asset, _ = mock_ticker

    asset.history.side_effect = ConnectionError(
        "Simulated network failure"
    )

    with pytest.raises(ConnectionError):

        md.get_market_data("AAPL")


# ==========================================
# SIMPLE AND LOGARITHMIC RETURNS
# ==========================================

def test_simple_returns(market_df):

    close = market_df["Close"].to_numpy()

    expected = close[1:] / close[:-1] - 1

    np.testing.assert_allclose(
        market_df["Returns"].iloc[1:],
        expected
    )


def test_log_returns(market_df):

    close = market_df["Close"].to_numpy()

    expected = np.log(
        close[1:] / close[:-1]
    )

    np.testing.assert_allclose(
        market_df["Log Returns"].iloc[1:],
        expected,
        atol=1e-12
    )


def test_first_return_is_nan(market_df):

    assert np.isnan(
        market_df["Returns"].iloc[0]
    )

    assert np.isnan(
        market_df["Log Returns"].iloc[0]
    )


def test_return_conversion(market_df):

    simple = market_df["Returns"].iloc[1:]

    logarithmic = (
        market_df["Log Returns"].iloc[1:]
    )

    np.testing.assert_allclose(
        np.expm1(logarithmic),
        simple,
        atol=1e-12
    )


@pytest.mark.parametrize("price", [0.0, -10.0])
def test_nonpositive_price_log_returns(
    mock_ticker, price
):

    asset, _ = mock_ticker

    raw = asset.history.return_value.copy()

    raw.iloc[10, raw.columns.get_loc("Close")] = price

    asset.history.return_value = raw

    result = md.get_market_data("AAPL")

    assert np.isnan(
        result["Log Returns"].iloc[10]
    )

    assert np.isnan(
        result["Log Returns"].iloc[11]
    )


# ==========================================
# MOVING AVERAGES
# ==========================================

@pytest.mark.parametrize("window", [20, 50, 200])
def test_moving_average(market_df, window):

    expected = np.mean(
        market_df["Close"].iloc[-window:]
    )

    actual = market_df[
        f"SMA {window}"
    ].iloc[-1]

    assert actual == pytest.approx(expected)


@pytest.mark.parametrize("window", [20, 50, 200])
def test_moving_average_warmup(market_df, window):

    series = market_df[f"SMA {window}"]

    assert series.iloc[:window-1].isna().all()

    assert np.isfinite(
        series.iloc[window-1]
    )


# ==========================================
# REALIZED VOLATILITY
# ==========================================

@pytest.mark.parametrize("window", [20, 60])
def test_realized_volatility(market_df, window):

    log_returns = (
        market_df["Log Returns"]
        .iloc[-window:]
        .to_numpy()
    )

    expected = (
        np.std(log_returns, ddof=1)
        * np.sqrt(252)
    )

    actual = market_df[
        f"Realized Volatility {window}D"
    ].iloc[-1]

    assert actual == pytest.approx(expected)


@pytest.mark.parametrize("window", [20, 60])
def test_realized_volatility_nonnegative(
    market_df, window
):

    volatility = market_df[
        f"Realized Volatility {window}D"
    ].dropna()

    assert (volatility >= 0).all()


@pytest.mark.parametrize("window", [20, 60])
def test_realized_volatility_warmup(
    market_df, window
):

    series = market_df[
        f"Realized Volatility {window}D"
    ]

    assert series.iloc[:window].isna().all()

    assert np.isfinite(
        series.iloc[window]
    )


# ==========================================
# DRAWDOWN
# ==========================================

def test_drawdown_formula(market_df):

    close = market_df["Close"].to_numpy()

    peaks = np.maximum.accumulate(close)

    expected = close / peaks - 1

    np.testing.assert_allclose(
        market_df["Drawdown"],
        expected
    )


def test_drawdown_nonpositive(market_df):

    assert (
        market_df["Drawdown"] <= 0
    ).all()


def test_drawdown_known_example(mock_ticker):

    asset, _ = mock_ticker

    asset.history.return_value = pd.DataFrame({
        "Close": [100, 120, 90, 130, 104]
    }, index=pd.bdate_range(
        "2025-01-01", periods=5
    ))

    result = md.get_market_data("AAPL")

    expected = [
        0,
        0,
        -0.25,
        0,
        -0.20
    ]

    np.testing.assert_allclose(
        result["Drawdown"],
        expected,
        atol=1e-12
    )


# ==========================================
# MARKET STATISTICS
# ==========================================

def test_statistics_output(market_df):

    result = md.market_statistics(market_df)

    assert set(result) == {
        "Last Price",
        "Daily Return",
        "Total Return",
        "Annualized Arithmetic Return",
        "Annualized Volatility",
        "Sharpe Ratio",
        "Maximum Drawdown",
        "Best Daily Return",
        "Worst Daily Return",
        "Observations"
    }


def test_statistics_last_price(market_df):

    result = md.market_statistics(market_df)

    assert result["Last Price"] == pytest.approx(
        market_df["Close"].iloc[-1]
    )


def test_statistics_daily_return(market_df):

    result = md.market_statistics(market_df)

    assert result["Daily Return"] == pytest.approx(
        market_df["Returns"].iloc[-1]
    )


def test_statistics_total_return(market_df):

    result = md.market_statistics(market_df)

    expected = (
        market_df["Close"].iloc[-1]
        / market_df["Close"].iloc[0]
        - 1
    )

    assert result["Total Return"] == pytest.approx(
        expected
    )


@pytest.mark.parametrize("days", [252, 365])
def test_statistics_annualized_return(
    market_df, days
):

    result = md.market_statistics(
        market_df,
        trading_days=days
    )

    expected = (
        market_df["Returns"].dropna().mean()
        * days
    )

    assert result[
        "Annualized Arithmetic Return"
    ] == pytest.approx(expected)


@pytest.mark.parametrize("days", [252, 365])
def test_statistics_annualized_volatility(
    market_df, days
):

    result = md.market_statistics(
        market_df,
        trading_days=days
    )

    expected = (
        market_df["Returns"].dropna().std()
        * np.sqrt(days)
    )

    assert result[
        "Annualized Volatility"
    ] == pytest.approx(expected)


@pytest.mark.parametrize("rf", [0.0, 0.02, 0.05])
def test_statistics_sharpe(market_df, rf):

    result = md.market_statistics(
        market_df,
        risk_free_rate=rf
    )

    returns = (
        market_df["Returns"].dropna()
    )

    expected = (
        returns.mean() * 252 - rf
    ) / (
        returns.std() * np.sqrt(252)
    )

    assert result["Sharpe Ratio"] == pytest.approx(
        expected
    )


def test_statistics_maximum_drawdown(market_df):

    result = md.market_statistics(market_df)

    assert result[
        "Maximum Drawdown"
    ] == pytest.approx(
        market_df["Drawdown"].min()
    )


def test_statistics_best_worst_day(market_df):

    result = md.market_statistics(market_df)

    returns = market_df["Returns"].dropna()

    assert result["Best Daily Return"] == pytest.approx(
        returns.max()
    )

    assert result["Worst Daily Return"] == pytest.approx(
        returns.min()
    )


def test_statistics_observations(market_df):

    result = md.market_statistics(market_df)

    assert result["Observations"] == 259


def test_statistics_zero_volatility():

    df = pd.DataFrame({
        "Close": [100, 100, 100, 100],
        "Returns": [np.nan, 0, 0, 0],
        "Drawdown": [0, 0, 0, 0]
    })

    result = md.market_statistics(df)

    assert result["Annualized Volatility"] == 0

    assert np.isnan(
        result["Sharpe Ratio"]
    )


def test_statistics_nonfinite_returns():

    df = pd.DataFrame({
        "Close": [100, 101, 100, 102, 103],
        "Returns": [
            np.nan, 0.01, np.inf, -np.inf, 0.02
        ],
        "Drawdown": [0, 0, -0.01, 0, 0]
    })

    result = md.market_statistics(df)

    assert result["Observations"] == 2

    assert result[
        "Annualized Arithmetic Return"
    ] == pytest.approx(0.015 * 252)


@pytest.mark.parametrize(
    "returns",
    [
        [np.nan, np.nan],
        [np.nan, 0.01],
        [np.inf, -np.inf]
    ]
)
def test_statistics_insufficient_data(returns):

    df = pd.DataFrame({
        "Returns": returns,
        "Close": [100, 101],
        "Drawdown": [0, 0]
    })

    with pytest.raises(
        ValueError,
        match="Insufficient market observations"
    ):

        md.market_statistics(df)


# ==========================================
# OPTION EXPIRATIONS
# ==========================================

def test_option_expirations(mock_ticker):

    asset, factory = mock_ticker

    result = md.get_option_expirations("AAPL")

    assert result == [
        "2027-01-15",
        "2027-03-19"
    ]

    assert isinstance(result, list)

    factory.assert_called_once_with("AAPL")


def test_option_expirations_empty(mock_ticker):

    asset, _ = mock_ticker

    asset.options = ()

    with pytest.raises(
        ValueError,
        match="No options available"
    ):

        md.get_option_expirations("INVALID")


# ==========================================
# OPTION CHAIN FIXTURE
# ==========================================

@pytest.fixture
def option_chain(mock_ticker):

    asset, _ = mock_ticker

    calls = pd.DataFrame({
        "strike": [90, 100, 110],
        "bid": [12.0, 5.0, 1.0],
        "ask": [12.4, 5.4, 1.2],
        "impliedVolatility": [0.25, 0.20, 0.22],
        "volume": [100, 200, 150],
        "openInterest": [500, 700, 300]
    })

    puts = pd.DataFrame({
        "strike": [90, 100, 110],
        "bid": [1.0, 4.0, 10.0],
        "ask": [1.2, 4.4, 10.5],
        "impliedVolatility": [0.24, 0.21, 0.23],
        "volume": [80, 120, 200],
        "openInterest": [400, 500, 600]
    })

    asset.option_chain.return_value = SimpleNamespace(
        calls=calls,
        puts=puts
    )

    return md.get_option_chain(
        "AAPL",
        "2027-01-15"
    )


def test_option_chain_dimensions(option_chain):

    assert len(option_chain) == 6


def test_option_chain_instrument_types(option_chain):

    assert list(option_chain["Option Type"]) == [
        "call", "call", "call",
        "put", "put", "put"
    ]


def test_option_chain_expiration(option_chain):

    assert (
        option_chain["Expiration"] == "2027-01-15"
    ).all()


def test_option_chain_mid_price(option_chain):

    expected = (
        option_chain["bid"]
        + option_chain["ask"]
    ) / 2

    np.testing.assert_allclose(
        option_chain["Mid Price"],
        expected
    )


def test_option_chain_bid_ask_spread(option_chain):

    expected = (
        option_chain["ask"]
        - option_chain["bid"]
    )

    np.testing.assert_allclose(
        option_chain["Bid Ask Spread"],
        expected
    )


def test_option_chain_relative_spread(option_chain):

    expected = (
        option_chain["ask"]
        - option_chain["bid"]
    ) / (
        (option_chain["ask"] + option_chain["bid"]) / 2
    )

    np.testing.assert_allclose(
        option_chain["Relative Spread"],
        expected
    )


def test_option_chain_implied_volatility(option_chain):

    np.testing.assert_allclose(
        option_chain["Implied Volatility (%)"],
        option_chain["impliedVolatility"] * 100
    )


def test_option_chain_api_parameters(mock_ticker):

    asset, factory = mock_ticker

    quotes = pd.DataFrame({
        "strike": [100],
        "bid": [5.0],
        "ask": [5.2],
        "impliedVolatility": [0.20]
    })

    asset.option_chain.return_value = SimpleNamespace(
        calls=quotes,
        puts=quotes
    )

    md.get_option_chain(
        "AAPL",
        "2027-01-15"
    )

    factory.assert_called_once_with("AAPL")

    asset.option_chain.assert_called_once_with(
        "2027-01-15"
    )


@pytest.mark.parametrize(
    "bid, ask",
    [
        (-1.0, 2.0),
        (2.0, 1.0),
        (0.0, 0.0),
        (1.0, -1.0),
        (np.nan, 2.0),
        (1.0, np.nan)
    ]
)
def test_invalid_option_quotes(
    mock_ticker, bid, ask
):

    asset, _ = mock_ticker

    quotes = pd.DataFrame({
        "strike": [100],
        "bid": [bid],
        "ask": [ask],
        "impliedVolatility": [0.20]
    })

    asset.option_chain.return_value = SimpleNamespace(
        calls=quotes,
        puts=quotes
    )

    result = md.get_option_chain(
        "AAPL", "2027-01-15"
    )

    assert result["Mid Price"].isna().all()

    assert result["Bid Ask Spread"].isna().all()

    assert result["Relative Spread"].isna().all()


@pytest.mark.parametrize(
    "bid, ask, expected_mid, expected_spread",
    [
        (0.0, 2.0, 1.0, 2.0),
        (2.0, 2.0, 2.0, 0.0)
    ]
)
def test_valid_boundary_quotes(
    mock_ticker,
    bid,
    ask,
    expected_mid,
    expected_spread
):

    asset, _ = mock_ticker

    quotes = pd.DataFrame({
        "strike": [100],
        "bid": [bid],
        "ask": [ask],
        "impliedVolatility": [0.20]
    })

    asset.option_chain.return_value = SimpleNamespace(
        calls=quotes,
        puts=quotes
    )

    result = md.get_option_chain(
        "AAPL", "2027-01-15"
    )

    assert result["Mid Price"].iloc[0] == (
        pytest.approx(expected_mid)
    )

    assert result["Bid Ask Spread"].iloc[0] == (
        pytest.approx(expected_spread)
    )


def test_option_chain_does_not_modify_source(
    mock_ticker
):

    asset, _ = mock_ticker

    quotes = pd.DataFrame({
        "strike": [100],
        "bid": [5.0],
        "ask": [5.2],
        "impliedVolatility": [0.20]
    })

    original = quotes.copy(deep=True)

    asset.option_chain.return_value = SimpleNamespace(
        calls=quotes,
        puts=quotes
    )

    md.get_option_chain(
        "AAPL", "2027-01-15"
    )

    pd.testing.assert_frame_equal(
        quotes, original
    )


# ==========================================
# CORRELATION ANALYSIS
# ==========================================

@pytest.fixture
def correlation_result(monkeypatch):

    dates = pd.bdate_range(
        "2025-01-01", periods=5
    )

    x = np.array([
        0.01, -0.02, 0.03, -0.01, 0.02
    ])

    datasets = {
        "A": pd.DataFrame(
            {"Returns": x},
            index=dates
        ),
        "B": pd.DataFrame(
            {"Returns": 2*x},
            index=dates
        ),
        "C": pd.DataFrame(
            {"Returns": -x},
            index=dates
        )
    }

    def fake_market_data(ticker, period="1y"):

        return datasets[ticker].copy()

    monkeypatch.setattr(
        md,
        "get_market_data",
        fake_market_data
    )

    return md.market_correlation(
        ["A", "B", "C"]
    )


def test_correlation_dimensions(correlation_result):

    aligned, corr = correlation_result

    assert aligned.shape == (5, 3)

    assert corr.shape == (3, 3)


def test_correlation_diagonal(correlation_result):

    _, corr = correlation_result

    np.testing.assert_allclose(
        np.diag(corr), 1
    )


def test_correlation_symmetry(correlation_result):

    _, corr = correlation_result

    np.testing.assert_allclose(
        corr, corr.T
    )


def test_perfect_positive_correlation(
    correlation_result
):

    _, corr = correlation_result

    assert corr.loc["A", "B"] == pytest.approx(1)


def test_perfect_negative_correlation(
    correlation_result
):

    _, corr = correlation_result

    assert corr.loc["A", "C"] == pytest.approx(-1)


def test_correlation_bounds(correlation_result):

    _, corr = correlation_result

    assert np.all(
        np.abs(corr.to_numpy()) <= 1 + 1e-12
    )


def test_correlation_timezone_alignment(monkeypatch):

    dates = pd.bdate_range(
        "2025-01-01", periods=5
    )

    returns = [0.01, -0.02, 0.03, 0.01, 0.02]

    datasets = {
        "A": pd.DataFrame(
            {"Returns": returns},
            index=dates.tz_localize("Europe/Paris")
        ),
        "B": pd.DataFrame(
            {"Returns": returns},
            index=dates.tz_localize("America/New_York")
        )
    }

    monkeypatch.setattr(
        md,
        "get_market_data",
        lambda ticker, period="1y":
            datasets[ticker].copy()
    )

    aligned, corr = md.market_correlation(
        ["A", "B"]
    )

    assert len(aligned) == 5
    assert aligned.index.tz is None

    assert corr.loc["A", "B"] == pytest.approx(1)


def test_correlation_overlapping_dates(monkeypatch):

    dates = pd.bdate_range(
        "2025-01-01", periods=6
    )

    datasets = {
        "A": pd.DataFrame(
            {"Returns": [0.01, 0.02, 0.03, 0.04]},
            index=dates[:4]
        ),
        "B": pd.DataFrame(
            {"Returns": [0.02, 0.03, 0.04, 0.05]},
            index=dates[2:]
        )
    }

    monkeypatch.setattr(
        md,
        "get_market_data",
        lambda ticker, period="1y":
            datasets[ticker].copy()
    )

    aligned, corr = md.market_correlation(
        ["A", "B"]
    )

    assert len(aligned) == 2

    assert aligned.index.equals(
        dates[2:4]
    )


def test_correlation_insufficient_overlap(
    monkeypatch
):

    datasets = {
        "A": pd.DataFrame(
            {"Returns": [0.01, 0.02]},
            index=pd.bdate_range(
                "2025-01-01", periods=2
            )
        ),
        "B": pd.DataFrame(
            {"Returns": [0.02, 0.03]},
            index=pd.bdate_range(
                "2025-02-01", periods=2
            )
        )
    }

    monkeypatch.setattr(
        md,
        "get_market_data",
        lambda ticker, period="1y":
            datasets[ticker].copy()
    )

    with pytest.raises(
        ValueError,
        match="Insufficient overlapping observations"
    ):

        md.market_correlation(["A", "B"])


def test_correlation_missing_returns(monkeypatch):

    dates = pd.bdate_range(
        "2025-01-01", periods=4
    )

    datasets = {
        "A": pd.DataFrame(
            {"Returns": [np.nan, 0.01, 0.02, 0.03]},
            index=dates
        ),
        "B": pd.DataFrame(
            {"Returns": [0.01, 0.02, np.nan, 0.04]},
            index=dates
        )
    }

    monkeypatch.setattr(
        md,
        "get_market_data",
        lambda ticker, period="1y":
            datasets[ticker].copy()
    )

    aligned, corr = md.market_correlation(
        ["A", "B"]
    )

    assert len(aligned) == 2

    assert aligned.notna().all().all()


# ==========================================
# HISTORICAL RETURNS FOR RISK ENGINE
# ==========================================

def test_historical_returns_output(monkeypatch):

    df = pd.DataFrame({
        "Returns": [
            np.nan, 0.01, -0.02, 0.03
        ]
    })

    monkeypatch.setattr(
        md,
        "get_market_data",
        lambda ticker, period="5y": df.copy()
    )

    result = md.get_historical_returns("AAPL")

    assert isinstance(result, np.ndarray)

    np.testing.assert_allclose(
        result,
        [0.01, -0.02, 0.03]
    )


def test_historical_returns_cleaning(monkeypatch):

    df = pd.DataFrame({
        "Returns": [
            np.nan,
            np.inf,
            -np.inf,
            0.02,
            -0.03
        ]
    })

    monkeypatch.setattr(
        md,
        "get_market_data",
        lambda ticker, period="5y": df.copy()
    )

    result = md.get_historical_returns("AAPL")

    np.testing.assert_allclose(
        result,
        [0.02, -0.03]
    )


@pytest.mark.parametrize("invalid", [-1.0, -1.5])
def test_historical_returns_gbm_validation(
    monkeypatch, invalid
):

    df = pd.DataFrame({
        "Returns": [0.01, invalid, 0.02]
    })

    monkeypatch.setattr(
        md,
        "get_market_data",
        lambda ticker, period="5y": df.copy()
    )

    with pytest.raises(
        ValueError,
        match="Returns incompatible with GBM"
    ):

        md.get_historical_returns("AAPL")


def test_historical_returns_period_forwarding(
    monkeypatch
):

    fake = Mock(return_value=pd.DataFrame({
        "Returns": [0.01, 0.02]
    }))

    monkeypatch.setattr(
        md,
        "get_market_data",
        fake
    )

    md.get_historical_returns(
        "AAPL", period="10y"
    )

    fake.assert_called_once_with(
        "AAPL", period="10y"
    )
