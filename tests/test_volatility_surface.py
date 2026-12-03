import numpy as np
import pytest

from engines.pricing.volatility_surface import (
    generate_volatility_surface
)


# ==========================================
# SHARED VOLATILITY SURFACE
# ==========================================

@pytest.fixture(scope="module")
def surface():

    return generate_volatility_surface(
        S=100,
        r=0.05,
        base_vol=0.20,
        skew=-0.15,
        curvature=0.40,
        term_structure=0.025
    )


# ==========================================
# SURFACE STRUCTURE
# ==========================================

def test_surface_dimensions(surface):

    assert len(surface) == 279


def test_strike_count(surface):

    assert surface["Strike"].nunique() == 31


def test_maturity_count(surface):

    assert surface["Maturity"].nunique() == 9


def test_required_columns(surface):

    required = {
        "Maturity",
        "Strike",
        "Moneyness",
        "Option Type",
        "Synthetic Price",
        "Original Volatility",
        "Implied Volatility",
        "Recovery Error"
    }

    assert required.issubset(surface.columns)


def test_unique_strike_maturity_pairs(surface):

    assert not surface.duplicated(
        subset=["Strike", "Maturity"]
    ).any()


# ==========================================
# NUMERICAL INTEGRITY
# ==========================================

def test_no_missing_volatility(surface):

    assert surface["Implied Volatility"].notna().all()


def test_finite_volatility(surface):

    assert np.isfinite(
        surface["Implied Volatility"]
    ).all()


def test_positive_volatility(surface):

    assert (
        surface["Implied Volatility"] > 0
    ).all()


def test_positive_option_prices(surface):

    assert (
        surface["Synthetic Price"] > 0
    ).all()


def test_volatility_recovery(surface):

    assert np.allclose(
        surface["Original Volatility"],
        surface["Implied Volatility"],
        atol=1e-6,
        rtol=0
    )


def test_maximum_recovery_error(surface):

    assert (
        surface["Recovery Error"].abs().max()
        < 1e-6
    )


# ==========================================
# MONEYNESS CONSISTENCY
# ==========================================

def test_moneyness_definition(surface):

    assert np.allclose(
        surface["Moneyness"],
        surface["Strike"] / 100
    )


def test_moneyness_range(surface):

    assert surface["Moneyness"].min() == pytest.approx(
        0.75
    )

    assert surface["Moneyness"].max() == pytest.approx(
        1.25
    )


# ==========================================
# VOLATILITY SMILE
# ==========================================

def test_symmetric_smile():

    df = generate_volatility_surface(
        S=100,
        r=0.05,
        base_vol=0.20,
        skew=0,
        curvature=0.50,
        term_structure=0
    )

    maturity = df["Maturity"].min()

    smile = df[df["Maturity"] == maturity]

    atm = smile.loc[
        np.isclose(smile["Moneyness"], 1),
        "Implied Volatility"
    ].iloc[0]

    left = smile.loc[
        smile["Moneyness"].idxmin(),
        "Implied Volatility"
    ]

    right = smile.loc[
        smile["Moneyness"].idxmax(),
        "Implied Volatility"
    ]

    assert left > atm
    assert right > atm


# ==========================================
# VOLATILITY SKEW
# ==========================================

def test_negative_skew():

    df = generate_volatility_surface(
        S=100,
        r=0.05,
        base_vol=0.20,
        skew=-0.20,
        curvature=0,
        term_structure=0
    )

    maturity = df["Maturity"].min()

    smile = df[
        df["Maturity"] == maturity
    ].sort_values("Moneyness")

    assert np.all(
        np.diff(smile["Implied Volatility"]) < 0
    )


# ==========================================
# TERM STRUCTURE
# ==========================================

def test_positive_term_structure(surface):

    atm = surface[
        np.isclose(surface["Moneyness"], 1)
    ].sort_values("Maturity")

    assert np.all(
        np.diff(atm["Implied Volatility"]) > 0
    )


# ==========================================
# FLAT VOLATILITY SURFACE
# ==========================================

def test_flat_surface():

    df = generate_volatility_surface(
        S=100,
        r=0.05,
        base_vol=0.20,
        skew=0,
        curvature=0,
        term_structure=0
    )

    assert np.allclose(
        df["Implied Volatility"],
        0.20,
        atol=1e-6,
        rtol=0
    )
    