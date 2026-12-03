import streamlit as st
import numpy as np
import plotly.graph_objects as go
from engines.pricing.implied_volatility import implied_volatility
from engines.pricing.volatility_surface import generate_volatility_surface

def render(S, K, T, r, sigma, option_type, call, put):

    st.header("Implied Volatility Analytics")

    st.caption(
        "Volatility inversion | Smile | Skew | "
        "Term structure | Synthetic market data"
    )

    # IMPLIED VOLATILITY CALCULATOR

    st.subheader("Implied Volatility Calculator")

    market_price = st.number_input(
        "Observed option premium (€)",
        min_value=0.000001,
        value=float(call if option_type == "call" else put),
        step=0.10,
        format="%.6f",
        key="iv_market_price"
    )

    try:

        recovered_iv = implied_volatility(
            market_price,
            S, K, T, r,
            option_type
        )

        a, b, c = st.columns(3)

        a.metric(
            "Market Premium",
            f"€{market_price:.4f}"
        )

        b.metric(
            "Implied Volatility",
            f"{recovered_iv:.2%}"
        )

        c.metric(
            "Volatility Difference",
            f"{(recovered_iv-sigma)*100:+.2f} pp"
        )

    except ValueError as e:

        st.warning(str(e))

    st.divider()

    # SURFACE PARAMETERS

    st.subheader("Volatility Surface Calibration")

    c1, c2, c3, c4 = st.columns(4)

    base_vol = c1.slider(
        "Base Volatility (%)",
        10.0, 60.0, 20.0,
        step=0.5
    ) / 100

    skew = c2.slider(
        "Volatility Skew",
        -0.40, 0.40, -0.15,
        step=0.01
    )

    curvature = c3.slider(
        "Smile Curvature",
        0.0, 1.0, 0.40,
        step=0.05
    )

    term_structure = c4.slider(
        "Term Structure",
        -0.02, 0.08, 0.025,
        step=0.005
    )

    df_vol = generate_volatility_surface(
        S=S,
        r=r,
        base_vol=base_vol,
        skew=skew,
        curvature=curvature,
        term_structure=term_structure
    )

    surface = df_vol.pivot(
        index="Maturity",
        columns="Moneyness",
        values="Implied Volatility"
    )

    # SURFACE METRICS

    m1, m2, m3, m4 = st.columns(4)

    m1.metric(
        "Option Contracts",
        len(df_vol)
    )

    m2.metric(
        "Minimum IV",
        f"{df_vol['Implied Volatility'].min():.2%}"
    )

    m3.metric(
        "Maximum IV",
        f"{df_vol['Implied Volatility'].max():.2%}"
    )

    m4.metric(
        "Successful Inversions",
        f"{df_vol['Implied Volatility'].notna().mean():.1%}"
    )

    # 3D VOLATILITY SURFACE

    st.subheader("3D Implied Volatility Surface")

    fig_surface = go.Figure(
        data=[
            go.Surface(
                x=surface.columns.to_numpy(),
                y=surface.index.to_numpy(),
                z=surface.to_numpy() * 100,
                colorscale="Viridis",
                colorbar=dict(
                    title="IV (%)"
                ),
                contours=dict(
                    z=dict(
                        show=True,
                        usecolormap=True,
                        project_z=True
                    )
                )
            )
        ]
    )

    fig_surface.update_layout(
        template="cn_terminal",
        height=650,
        scene=dict(
            xaxis_title="Moneyness (K/S)",
            yaxis_title="Maturity (Years)",
            zaxis_title="Implied Volatility (%)",
            camera=dict(
                eye=dict(
                    x=1.6,
                    y=1.6,
                    z=1.2
                )
            )
        ),
        margin=dict(
            l=0, r=0, b=0, t=30
        )
    )

    st.plotly_chart(
        fig_surface,
        width="stretch"
    , theme=None)

    st.divider()

    # VOLATILITY SMILE AND TERM STRUCTURE

    left, right = st.columns(2)

    with left:

        st.subheader("Volatility Smile")

        selected_maturity = st.selectbox(
            "Select maturity",
            sorted(df_vol["Maturity"].unique()),
            index=5,
            format_func=lambda x: f"{x:.2f} years"
        )

        smile = df_vol[
            df_vol["Maturity"] == selected_maturity
        ]

        fig_smile = go.Figure()

        fig_smile.add_trace(
            go.Scatter(
                x=smile["Moneyness"],
                y=smile["Implied Volatility"] * 100,
                mode="lines+markers",
                line=dict(
                    color="#00D4AA",
                    width=3
                ),
                name="Implied Volatility"
            )
        )

        fig_smile.add_vline(
            x=1,
            line_dash="dash",
            annotation_text="ATM Spot"
        )

        fig_smile.update_layout(
            template="cn_terminal",
            xaxis_title="Moneyness (K/S)",
            yaxis_title="Implied Volatility (%)",
            height=400
        )

        st.plotly_chart(
            fig_smile,
            width="stretch"
        , theme=None)

    with right:

        st.subheader("Volatility Term Structure")

        selected_moneyness = st.selectbox(
            "Select moneyness",
            sorted(df_vol["Moneyness"].unique()),
            index=15,
            format_func=lambda x: f"{x:.1%}"
        )

        term = df_vol[
            np.isclose(
                df_vol["Moneyness"],
                selected_moneyness
            )
        ]

        fig_term = go.Figure()

        fig_term.add_trace(
            go.Scatter(
                x=term["Maturity"],
                y=term["Implied Volatility"] * 100,
                mode="lines+markers",
                line=dict(
                    color="#6495ED",
                    width=3
                ),
                name="Term Structure"
            )
        )

        fig_term.update_layout(
            template="cn_terminal",
            xaxis_title="Maturity (Years)",
            yaxis_title="Implied Volatility (%)",
            height=400
        )

        st.plotly_chart(
            fig_term,
            width="stretch"
        , theme=None)

    # VOLATILITY HEATMAP

    st.subheader("Volatility Heatmap")

    fig_heatmap = go.Figure(
        data=go.Heatmap(
            x=surface.columns.to_numpy(),
            y=surface.index.to_numpy(),
            z=surface.to_numpy() * 100,
            colorscale="Viridis",
            colorbar=dict(
                title="IV (%)"
            ),
            hovertemplate=(
                "Moneyness: %{x:.2f}<br>"
                "Maturity: %{y:.2f}Y<br>"
                "IV: %{z:.2f}%"
                "<extra></extra>"
            )
        )
    )

    fig_heatmap.update_layout(
        template="cn_terminal",
        xaxis_title="Moneyness (K/S)",
        yaxis_title="Maturity (Years)",
        height=450
    )

    st.plotly_chart(
        fig_heatmap,
        width="stretch"
    , theme=None)

    # OPTION CHAIN

    st.subheader("Synthetic Option Chain")

    st.dataframe(
        df_vol,
        width="stretch",
        hide_index=True
    )

    st.download_button(
        label="Export Option Chain — CSV",
        data=df_vol.to_csv(index=False),
        file_name="cn_quant_lab_volatility.csv",
        mime="text/csv"
    )

    st.info(
        "Research model using synthetic option prices. "
        "Not calibrated to live market quotes. "
        "Static arbitrage-free conditions are not guaranteed."
    )

