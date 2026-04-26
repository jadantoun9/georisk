import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
from plotly.subplots import make_subplots

from utils.styling import PLOTLY_DARK, COLORS, inject_css
from utils.helpers import pct_change_from_start, format_delta, add_event_markers
from data.fetch_fred import get_all_fred_data
from data.fetch_markets import get_all_market_data
from data.gpr_data import get_gpr_data


def _apply_dark(fig):
    fig.update_layout(**PLOTLY_DARK)
    return fig


def _metric_card(label, value, delta_pct, fmt="{:.2f}"):
    delta_str = format_delta(delta_pct)
    delta_class = "delta-up" if delta_pct >= 0 else "delta-down"
    arrow = "▲" if delta_pct >= 0 else "▼"
    try:
        val_str = fmt.format(value)
    except Exception:
        val_str = str(value)
    return f"""
    <div class="metric-card">
        <div class="metric-label">{label}</div>
        <div class="metric-value">{val_str}</div>
        <div class="{delta_class}">{arrow} {delta_str} since event start</div>
    </div>
    """


def _unavailable_card(label):
    return f"""
    <div class="metric-card">
        <div class="metric-label">{label}</div>
        <div class="metric-value" style="color:#555;">N/A</div>
        <div style="color:#555; font-size:11px;">Data unavailable</div>
    </div>
    """


def render(event):
    inject_css()

    start = event.get("start") or "2022-01-01"
    end = event.get("end") or "2023-12-31"
    milestones = event.get("milestones", [])
    event_name = event.get("name", "Selected Event")

    # ── Section 1: KPI Row ────────────────────────────────────────────────────
    st.markdown("<div class='section-header'>Market Overview</div>", unsafe_allow_html=True)

    with st.spinner("Fetching market data..."):
        fred_data = get_all_fred_data(start, end)
        market_data = get_all_market_data(start, end)

    brent = fred_data.get("brent_oil")
    gold  = fred_data.get("gold")
    vix   = fred_data.get("vix")
    usd   = fred_data.get("usd_index")

    def _kpi(series):
        if series is None:
            return None, None
        s = series.dropna()
        if len(s) == 0:
            return None, None
        return s.iloc[-1], pct_change_from_start(s)

    cols = st.columns(4)
    kpis = [
        (cols[0], "Brent Crude Oil", brent, "${:.2f}"),
        (cols[1], "Gold Price",      gold,  "${:.0f}"),
        (cols[2], "VIX Index",       vix,   "{:.2f}"),
        (cols[3], "USD Index",       usd,   "{:.2f}"),
    ]
    for col, label, series, fmt in kpis:
        val, pct = _kpi(series)
        with col:
            if val is None:
                st.markdown(_unavailable_card(label), unsafe_allow_html=True)
            else:
                st.markdown(_metric_card(label, val, pct, fmt), unsafe_allow_html=True)

    # ── Section 2: GPR Index ──────────────────────────────────────────────────
    st.markdown("<div class='section-header'>Geopolitical Risk Index</div>", unsafe_allow_html=True)

    with st.spinner("Loading GPR data..."):
        gpr_df = get_gpr_data()

    if gpr_df is None:
        st.error("GPR data unavailable. The source file could not be downloaded from matteoiacoviello.com.")
    else:
        gpr_col = "GPR" if "GPR" in gpr_df.columns else gpr_df.columns[0]
        gpr_series = gpr_df[gpr_col].dropna()

        fig_gpr = go.Figure()
        fig_gpr.add_trace(go.Scatter(
            x=gpr_series.index, y=gpr_series.values,
            mode="lines", name="GPR Index",
            line=dict(color=COLORS["secondary"], width=1.5),
            fill="tozeroy", fillcolor="rgba(255,107,53,0.1)",
        ))
        try:
            fig_gpr.add_vrect(
                x0=start, x1=end,
                fillcolor="rgba(255,68,68,0.12)",
                layer="below", line_width=0,
                annotation_text=event_name,
                annotation_position="top left",
                annotation_font_color="#ff4444",
                annotation_font_size=10,
            )
        except Exception:
            pass
        for date_str, label in milestones:
            try:
                fig_gpr.add_vline(
                    x=date_str, line_dash="dash",
                    line_color="#ff4444", opacity=0.7,
                    annotation_text=label,
                    annotation_position="top",
                    annotation_font_size=9,
                    annotation_font_color="#ff4444",
                )
            except Exception:
                pass
        fig_gpr.update_layout(
            **PLOTLY_DARK,
            title="Caldara-Iacoviello Geopolitical Risk Index (1985–Present)",
            xaxis_title="", yaxis_title="GPR Index",
            height=350,
            annotations=[dict(
                text="Source: Caldara & Iacoviello (2022)",
                xref="paper", yref="paper",
                x=1, y=-0.12, showarrow=False,
                font=dict(size=9, color="#555"), xanchor="right",
            )],
        )
        st.plotly_chart(fig_gpr, use_container_width=True)

        gpr_csv = gpr_series.reset_index()
        gpr_csv.columns = ["date", "GPR"]
        st.download_button(
            "⬇ Download GPR Data",
            data=gpr_csv.to_csv(index=False),
            file_name="gpr_data.csv",
            mime="text/csv",
            key="dl_gpr",
        )

    # ── Section 3: Oil + Gold/VIX ─────────────────────────────────────────────
    st.markdown("<div class='section-header'>Commodities & Fear Gauge</div>", unsafe_allow_html=True)

    wti = fred_data.get("wti_oil")

    col_oil, col_gold = st.columns(2)

    with col_oil:
        if brent is None and wti is None:
            st.error("Oil price data unavailable (FRED fetch failed).")
        else:
            fig_oil = go.Figure()
            if brent is not None:
                fig_oil.add_trace(go.Scatter(
                    x=brent.index, y=brent.values, name="Brent",
                    line=dict(color=COLORS["primary"], width=2),
                    fill="tozeroy", fillcolor="rgba(0,212,255,0.07)",
                ))
            if wti is not None:
                fig_oil.add_trace(go.Scatter(
                    x=wti.index, y=wti.values, name="WTI",
                    line=dict(color=COLORS["secondary"], width=2),
                ))
            for date_str, label in milestones:
                try:
                    fig_oil.add_vline(x=date_str, line_dash="dash", line_color="#ff4444", opacity=0.5)
                except Exception:
                    pass
            fig_oil.update_layout(
                **PLOTLY_DARK,
                title="Oil Prices — Brent & WTI",
                yaxis_title="USD/barrel", height=320,
            )
            st.plotly_chart(fig_oil, use_container_width=True)

    with col_gold:
        if gold is None and vix is None:
            st.error("Gold and VIX data unavailable (FRED fetch failed).")
        else:
            fig_gv = make_subplots(specs=[[{"secondary_y": True}]])
            if gold is not None:
                fig_gv.add_trace(go.Scatter(
                    x=gold.index, y=gold.values, name="Gold (USD/oz)",
                    line=dict(color=COLORS["gold"], width=2),
                ), secondary_y=False)
            if vix is not None:
                fig_gv.add_trace(go.Scatter(
                    x=vix.index, y=vix.values, name="VIX",
                    line=dict(color=COLORS["red"], width=2),
                ), secondary_y=True)
            fig_gv.update_layout(
                **PLOTLY_DARK,
                title="Safe Haven Demand vs. Market Fear",
                height=320,
            )
            fig_gv.update_yaxes(title_text="Gold (USD/oz)", secondary_y=False, gridcolor="#1a1a2e", linecolor="#2a2a4a")
            fig_gv.update_yaxes(title_text="VIX",           secondary_y=True,  gridcolor="#1a1a2e", linecolor="#2a2a4a")
            st.plotly_chart(fig_gv, use_container_width=True)

    # ── Section 4: Currency & CPI ─────────────────────────────────────────────
    st.markdown("<div class='section-header'>Currency · Inflation</div>", unsafe_allow_html=True)

    col_fx, col_cpi = st.columns(2)

    with col_fx:
        fx_map = {
            "EUR": fred_data.get("eur_usd"),
            "JPY": fred_data.get("jpy_usd"),
            "GBP": fred_data.get("gbp_usd"),
            "CNY": fred_data.get("cny_usd"),
        }
        fx_changes = {}
        for ccy, s in fx_map.items():
            if s is None:
                continue
            s = s.dropna()
            if len(s) >= 2:
                if ccy in ("JPY", "CNY"):
                    pct = -pct_change_from_start(s)
                else:
                    pct = pct_change_from_start(s)
                fx_changes[ccy] = pct

        if not fx_changes:
            st.error("Currency data unavailable (FRED fetch failed).")
        else:
            fx_df = pd.DataFrame({"currency": list(fx_changes.keys()), "pct_change": list(fx_changes.values())})
            fx_df = fx_df.sort_values("pct_change")
            fx_df["color"] = fx_df["pct_change"].apply(lambda x: COLORS["green"] if x >= 0 else COLORS["red"])
            fig_fx = go.Figure(go.Bar(
                y=fx_df["currency"], x=fx_df["pct_change"],
                orientation="h",
                marker_color=fx_df["color"],
                text=fx_df["pct_change"].apply(lambda x: f"{x:+.1f}%"),
                textposition="outside",
            ))
            fig_fx.update_layout(
                **PLOTLY_DARK,
                title="Currency Impact vs USD",
                xaxis_title="% Change", height=320,
            )
            st.plotly_chart(fig_fx, use_container_width=True)

    with col_cpi:
        us_cpi = fred_data.get("us_cpi")
        if us_cpi is None:
            st.error("US CPI data unavailable (FRED fetch failed).")
        else:
            s = us_cpi.dropna()
            cpi_pct = pct_change_from_start(s) if len(s) >= 2 else 0
            fig_cpi = go.Figure(go.Bar(
                x=["US CPI"], y=[cpi_pct],
                marker_color=[COLORS["primary"]],
                text=[f"{cpi_pct:+.1f}%"],
                textposition="outside",
            ))
            fig_cpi.update_layout(
                **PLOTLY_DARK,
                title="US CPI Inflation Change During Event",
                yaxis_title="% Change", height=320,
            )
            st.plotly_chart(fig_cpi, use_container_width=True)

    # ── Section 5: Correlation Heatmap ────────────────────────────────────────
    st.markdown("<div class='section-header'>Correlation Matrix</div>", unsafe_allow_html=True)

    all_series_raw = {
        "Brent":      fred_data.get("brent_oil"),
        "WTI":        fred_data.get("wti_oil"),
        "Gold":       fred_data.get("gold"),
        "VIX":        fred_data.get("vix"),
        "USD Index":  fred_data.get("usd_index"),
        "S&P 500":    market_data.get("sp500"),
        "Energy ETF": market_data.get("energy_etf"),
        "EM ETF":     market_data.get("em_etf"),
        "EUR/USD":    fred_data.get("eur_usd"),
        "10Y UST":    fred_data.get("us_10yr"),
    }
    all_series = {k: v for k, v in all_series_raw.items() if v is not None}

    if len(all_series) < 2:
        st.error("Not enough data to compute a correlation matrix. Most series failed to load.")
    else:
        corr_df = pd.DataFrame(all_series)
        corr_df = corr_df.resample("W").last().dropna(how="all")
        corr_matrix = corr_df.corr(method="pearson")

        fig_corr = px.imshow(
            corr_matrix,
            color_continuous_scale="RdBu_r",
            zmin=-1, zmax=1,
            text_auto=".2f",
            aspect="auto",
            title="Asset Correlation Matrix During Event",
        )
        fig_corr.update_layout(
            **PLOTLY_DARK,
            height=500,
            coloraxis_colorbar=dict(title="Pearson r", tickvals=[-1, -0.5, 0, 0.5, 1]),
        )
        fig_corr.update_traces(textfont_size=10)
        st.plotly_chart(fig_corr, use_container_width=True)

        st.download_button(
            "⬇ Download Correlation Matrix",
            data=corr_matrix.to_csv(),
            file_name="correlation_matrix.csv",
            mime="text/csv",
            key="dl_corr",
        )

        all_df = pd.DataFrame(all_series).reset_index()
        all_df.columns = ["date"] + list(all_series.keys())
        st.download_button(
            "⬇ Download All Dashboard Data",
            data=all_df.to_csv(index=False),
            file_name="dashboard_data.csv",
            mime="text/csv",
            key="dl_dashboard",
        )

    st.markdown("""
    <div class='footer'>
        Data: FRED (Federal Reserve Bank of St. Louis) · Yahoo Finance · World Bank ·
        Caldara &amp; Iacoviello (2022) Geopolitical Risk Index<br>
        Built for academic purposes · GeoRisk Terminal v1.0
    </div>
    """, unsafe_allow_html=True)
