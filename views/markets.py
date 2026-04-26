import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import plotly.express as px

from utils.styling import PLOTLY_DARK, COLORS, inject_css
from utils.helpers import rebase_to_100
from data.fetch_fred import get_all_fred_data
from data.fetch_markets import get_all_market_data, get_yfinance_volume, YFINANCE_TICKERS

ALL_ASSET_LABELS = {
    "brent_oil":   "Brent Oil",
    "wti_oil":     "WTI Oil",
    "gold":        "Gold",
    "vix":         "VIX",
    "usd_index":   "USD Index",
    "sp500":       "S&P 500",
    "energy_etf":  "Energy ETF (XLE)",
    "gold_etf":    "Gold ETF (GLD)",
    "em_etf":      "EM ETF (EEM)",
    "defense_etf": "Defense ETF (ITA)",
    "europe_etf":  "Europe ETF (VGK)",
    "nat_gas":     "Natural Gas",
}

DEFAULT_ASSETS = ["brent_oil", "gold", "sp500", "vix", "energy_etf"]


def render(event):
    inject_css()

    start = event.get("start") or "2022-01-01"
    end = event.get("end") or "2023-12-31"
    milestones = event.get("milestones", [])
    event_name = event.get("name", "Selected Event")

    # ── Data Loading ──────────────────────────────────────────────────────────
    with st.spinner("Fetching market data..."):
        fred_data = get_all_fred_data(start, end)
        market_data = get_all_market_data(start, end)

    # Combine all series — only include non-None
    all_series = {}
    for k in ["brent_oil", "wti_oil", "gold", "vix", "usd_index"]:
        if fred_data.get(k) is not None:
            all_series[k] = fred_data[k]
    for k, v in market_data.items():
        if v is not None:
            all_series[k] = v

    # ── Asset Selector ────────────────────────────────────────────────────────
    st.markdown("<div class='section-header'>Asset Selection</div>", unsafe_allow_html=True)

    available_keys = [k for k in ALL_ASSET_LABELS if k in all_series]
    unavailable_keys = [k for k in ALL_ASSET_LABELS if k not in all_series]

    if unavailable_keys:
        labels = ", ".join(ALL_ASSET_LABELS[k] for k in unavailable_keys)
        st.warning(f"Data unavailable for: {labels}")

    if not available_keys:
        st.error("No market data could be loaded. Check your API connections.")
        return

    default_available = [k for k in DEFAULT_ASSETS if k in available_keys]
    selected_keys = st.multiselect(
        "Select assets to analyze:",
        options=available_keys,
        default=default_available or available_keys[:3],
        format_func=lambda x: ALL_ASSET_LABELS.get(x, x),
    )

    if not selected_keys:
        st.warning("Please select at least one asset.")
        return

    selected_series = {ALL_ASSET_LABELS[k]: all_series[k] for k in selected_keys}
    combined_df = pd.DataFrame(selected_series).sort_index().dropna(how="all")

    # ── Section 1: Normalized Chart ───────────────────────────────────────────
    st.markdown("<div class='section-header'>Normalized Performance (Event Start = 100)</div>", unsafe_allow_html=True)

    rebased = rebase_to_100(combined_df)

    fig_norm = go.Figure()
    for i, col in enumerate(rebased.columns):
        s = rebased[col].dropna()
        color = COLORS["series"][i % len(COLORS["series"])]
        fig_norm.add_trace(go.Scatter(
            x=s.index, y=s.values, name=col,
            line=dict(color=color, width=2),
        ))

    for date_str, label in milestones:
        try:
            fig_norm.add_vline(
                x=date_str, line_dash="dash",
                line_color="#ff4444", opacity=0.6,
                annotation_text=label,
                annotation_position="top",
                annotation_font_size=9,
                annotation_font_color="#ff4444",
            )
        except Exception:
            pass

    fig_norm.add_hline(y=100, line_dash="dot", line_color="#555", opacity=0.8)
    fig_norm.update_layout(
        **PLOTLY_DARK,
        title=f"Normalized Asset Performance — {event_name}",
        yaxis_title="Index (Start = 100)",
        height=400,
    )
    st.plotly_chart(fig_norm, use_container_width=True)

    st.download_button(
        "⬇ Download Normalized Data",
        data=rebased.reset_index().rename(columns={"index": "date"}).to_csv(index=False),
        file_name="normalized_prices.csv",
        mime="text/csv",
        key="dl_norm",
    )

    # ── Section 2: Volatility + Drawdown + Volume ─────────────────────────────
    st.markdown("<div class='section-header'>Volatility · Drawdown · Volume</div>", unsafe_allow_html=True)

    col_vol, col_dd, col_vol_bar = st.columns(3)

    with col_vol:
        fig_vol = go.Figure()
        for i, col in enumerate(combined_df.columns):
            s = combined_df[col].dropna()
            if len(s) >= 30:
                rolling_vol = s.pct_change().rolling(30).std() * np.sqrt(252) * 100
                color = COLORS["series"][i % len(COLORS["series"])]
                fig_vol.add_trace(go.Scatter(
                    x=rolling_vol.index, y=rolling_vol.values, name=col,
                    line=dict(color=color, width=1.5),
                ))
        fig_vol.update_layout(
            **PLOTLY_DARK,
            title="30-Day Rolling Volatility (Ann.)",
            yaxis_title="Volatility (%)",
            height=320,
        )
        st.plotly_chart(fig_vol, use_container_width=True)

    with col_dd:
        fig_dd = go.Figure()
        for i, col in enumerate(combined_df.columns):
            s = combined_df[col].dropna()
            if len(s) >= 2:
                cummax = s.cummax()
                drawdown = (s - cummax) / cummax * 100
                color = COLORS["series"][i % len(COLORS["series"])]
                fig_dd.add_trace(go.Scatter(
                    x=drawdown.index, y=drawdown.values, name=col,
                    line=dict(color=color, width=1.5),
                    fill="tozeroy",
                    fillcolor=f"rgba({int(color[1:3],16)},{int(color[3:5],16)},{int(color[5:7],16)},0.06)",
                ))
        fig_dd.update_layout(
            **PLOTLY_DARK,
            title="Drawdown from Event Start",
            yaxis_title="Drawdown (%)",
            height=320,
        )
        st.plotly_chart(fig_dd, use_container_width=True)

    with col_vol_bar:
        fig_vbar = go.Figure()
        any_volume = False
        for etf_key, label, color in [
            ("energy_etf", "XLE Volume", COLORS["secondary"]),
            ("em_etf",     "EEM Volume", COLORS["primary"]),
        ]:
            ticker = YFINANCE_TICKERS.get(etf_key, "XLE")
            with st.spinner(f"Loading {label}..."):
                vol_series = get_yfinance_volume(ticker, label, start, end)
            if vol_series is not None and len(vol_series) > 0:
                fig_vbar.add_trace(go.Bar(
                    x=vol_series.index, y=vol_series.values,
                    name=label, marker_color=color, opacity=0.7,
                ))
                any_volume = True
        if not any_volume:
            st.error("Trading volume data unavailable (yfinance fetch failed).")
        else:
            fig_vbar.update_layout(
                **PLOTLY_DARK,
                title="Trading Volume — Energy & EM ETFs",
                yaxis_title="Volume",
                barmode="overlay",
                height=320,
            )
            st.plotly_chart(fig_vbar, use_container_width=True)

    # ── Section 3: Correlation Scatter Matrix ─────────────────────────────────
    st.markdown("<div class='section-header'>Pairwise Correlation Matrix</div>", unsafe_allow_html=True)

    if len(selected_keys) >= 2:
        splom_df = combined_df.dropna(how="all").resample("W").last().dropna(how="all")
        splom_df["Month"] = splom_df.index.to_period("M").astype(str)

        fig_splom = px.scatter_matrix(
            splom_df,
            dimensions=[c for c in splom_df.columns if c != "Month"],
            color="Month",
            title="Pairwise Asset Correlation Matrix",
            labels={col: col for col in splom_df.columns},
            opacity=0.6,
        )
        fig_splom.update_traces(
            diagonal_visible=False,
            showupperhalf=False,
            marker=dict(size=3),
        )
        fig_splom.update_layout(**PLOTLY_DARK, height=600)
        st.plotly_chart(fig_splom, use_container_width=True)
    else:
        st.info("Select at least 2 assets to see the correlation scatter matrix.")

    st.download_button(
        "⬇ Download Raw Price Data",
        data=combined_df.reset_index().rename(columns={"index": "date"}).to_csv(index=False),
        file_name="raw_prices.csv",
        mime="text/csv",
        key="dl_raw",
    )

    st.markdown("""
    <div class='footer'>
        Data: FRED (Federal Reserve Bank of St. Louis) · Yahoo Finance ·
        Caldara &amp; Iacoviello (2022) Geopolitical Risk Index<br>
        Built for academic purposes · GeoRisk Terminal v1.0
    </div>
    """, unsafe_allow_html=True)
