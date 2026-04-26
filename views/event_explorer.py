import streamlit as st
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from utils.styling import PLOTLY_DARK, COLORS, inject_css
from utils.helpers import pct_change_from_start, format_delta
from data.fetch_fred import get_all_fred_data
from data.fetch_markets import get_all_market_data
from data.gpr_data import get_gpr_data


def render(event):
    inject_css()

    start = event.get("start") or "2022-01-01"
    end = event.get("end") or "2023-12-31"
    milestones = event.get("milestones", [])
    event_name = event.get("name", "Selected Event")
    region = event.get("region", "—")
    tags = event.get("tags", [])
    description = event.get("description", "")

    # ── Section 1: Event Summary Card ────────────────────────────────────────
    tags_html = " ".join([f"<span class='event-tag'>{t}</span>" for t in tags]) if tags else ""
    st.markdown(f"""
    <div style="background: linear-gradient(135deg, #12121e 0%, #1a1a2e 100%);
                border: 1px solid #2a2a4a; border-radius: 10px; padding: 24px; margin-bottom: 20px;">
        <div style="font-size: 22px; font-weight: 800; color: #00d4ff; margin-bottom: 6px;">{event_name}</div>
        <div style="font-size: 12px; color: #888; margin-bottom: 10px;">
            📅 {start} → {end} &nbsp;|&nbsp; 🌐 {region}
        </div>
        <div style="margin-bottom: 12px;">{tags_html}</div>
        <div style="font-size: 14px; color: #ccc; line-height: 1.6;">{description if description else "No description provided."}</div>
    </div>
    """, unsafe_allow_html=True)

    # ── Data Loading ──────────────────────────────────────────────────────────
    with st.spinner("Loading event data..."):
        fred_data = get_all_fred_data(start, end)
        market_data = get_all_market_data(start, end)
        gpr_df = get_gpr_data()

    brent = fred_data.get("brent_oil")
    gold  = fred_data.get("gold")
    vix   = fred_data.get("vix")
    usd   = fred_data.get("usd_index")
    sp500 = market_data.get("sp500")

    gpr_event = None
    if gpr_df is not None:
        gpr_col = "GPR" if "GPR" in gpr_df.columns else gpr_df.columns[0]
        gpr_event = gpr_df[gpr_col].loc[start:end].dropna()

    # ── Section 2: Cascade Timeline ───────────────────────────────────────────
    st.markdown("<div class='section-header'>Cascade Timeline</div>", unsafe_allow_html=True)

    cascade_series = [
        (gpr_event, COLORS["secondary"], "GPR"),
        (brent,     COLORS["primary"],   "Brent"),
        (gold,      COLORS["gold"],      "Gold"),
        (vix,       COLORS["red"],       "VIX"),
        (usd,       COLORS["purple"],    "USD Index"),
    ]
    available = [(s, c, n) for s, c, n in cascade_series if s is not None and len(s.dropna()) > 0]

    if not available:
        st.error("No data available to render the cascade timeline.")
    else:
        n_rows = len(available)
        titles = [n for _, _, n in available]
        fig_cascade = make_subplots(
            rows=n_rows, cols=1,
            shared_xaxes=True,
            subplot_titles=titles,
            vertical_spacing=0.04,
            row_heights=[1] * n_rows,
        )
        for i, (s, color, name) in enumerate(available, start=1):
            s = s.dropna()
            fig_cascade.add_trace(go.Scatter(
                x=s.index, y=s.values,
                name=name,
                line=dict(color=color, width=1.5),
                fill="tozeroy",
                fillcolor=f"rgba({int(color[1:3],16)},{int(color[3:5],16)},{int(color[5:7],16)},0.08)",
                showlegend=True,
            ), row=i, col=1)

        for date_str, label in milestones:
            try:
                for row in range(1, n_rows + 1):
                    fig_cascade.add_vline(
                        x=date_str, line_dash="dash",
                        line_color="#ff4444", opacity=0.5,
                        row=row, col=1,
                    )
                fig_cascade.add_annotation(
                    x=date_str, y=1, yref="paper",
                    text=label, showarrow=False,
                    font=dict(size=8, color="#ff4444"),
                    textangle=-45, xanchor="left",
                )
            except Exception:
                pass

        fig_cascade.update_layout(
            **PLOTLY_DARK,
            height=200 * n_rows,
            title=f"Market Cascade — {event_name}",
            showlegend=True,
        )
        for i in range(1, n_rows + 1):
            fig_cascade.update_xaxes(gridcolor="#1a1a2e", linecolor="#2a2a4a", row=i, col=1)
            fig_cascade.update_yaxes(gridcolor="#1a1a2e", linecolor="#2a2a4a", row=i, col=1)

        st.plotly_chart(fig_cascade, use_container_width=True)

    # ── Section 3: Winners & Losers + Recovery ───────────────────────────────
    st.markdown("<div class='section-header'>Winners & Losers · Recovery Timeline</div>", unsafe_allow_html=True)

    all_assets_raw = {
        "Brent Oil":   brent,
        "WTI Oil":     fred_data.get("wti_oil"),
        "Gold":        gold,
        "VIX":         vix,
        "USD Index":   usd,
        "S&P 500":     sp500,
        "Energy ETF":  market_data.get("energy_etf"),
        "EM ETF":      market_data.get("em_etf"),
        "Defense ETF": market_data.get("defense_etf"),
    }
    all_assets = {k: v for k, v in all_assets_raw.items() if v is not None}

    if not all_assets:
        st.error("No asset data available for performance analysis.")
    else:
        perf = {}
        for name_a, s in all_assets.items():
            s = s.dropna()
            if len(s) >= 2:
                perf[name_a] = pct_change_from_start(s)

        col_wl, col_rec = st.columns(2)

        with col_wl:
            if perf:
                perf_df = pd.DataFrame({"asset": list(perf.keys()), "pct_change": list(perf.values())})
                perf_df = perf_df.sort_values("pct_change")
                perf_df["color"] = perf_df["pct_change"].apply(lambda x: COLORS["green"] if x >= 0 else COLORS["red"])
                fig_wl = go.Figure(go.Bar(
                    y=perf_df["asset"], x=perf_df["pct_change"],
                    orientation="h",
                    marker_color=perf_df["color"],
                    text=perf_df["pct_change"].apply(lambda x: f"{x:+.1f}%"),
                    textposition="outside",
                ))
                fig_wl.update_layout(
                    **PLOTLY_DARK,
                    title="Asset Performance During Event",
                    xaxis_title="% Change from Event Start",
                    height=380,
                )
                st.plotly_chart(fig_wl, use_container_width=True)

        with col_rec:
            recovery_days = {}
            for name_a, s in all_assets.items():
                s = s.dropna()
                if len(s) >= 2:
                    baseline = s.iloc[0]
                    peak_idx = s.values.argmax() if pct_change_from_start(s) > 0 else s.values.argmin()
                    post_peak = s.iloc[peak_idx:]
                    recovered_after = post_peak[post_peak >= baseline * 0.99]
                    if len(recovered_after) > 0:
                        days = (recovered_after.index[0] - s.index[0]).days
                        recovery_days[name_a] = max(0, days)
                    else:
                        recovery_days[name_a] = len(s)

            if recovery_days:
                rec_df = pd.DataFrame({"asset": list(recovery_days.keys()), "days": list(recovery_days.values())})
                rec_df = rec_df.sort_values("days")
                colors_rec = [COLORS["series"][i % len(COLORS["series"])] for i in range(len(rec_df))]
                fig_rec = go.Figure(go.Bar(
                    y=rec_df["asset"], x=rec_df["days"],
                    orientation="h",
                    marker_color=colors_rec,
                    text=rec_df["days"].apply(lambda x: f"{x}d"),
                    textposition="outside",
                ))
                fig_rec.update_layout(
                    **PLOTLY_DARK,
                    title="Days to Pre-Event Recovery",
                    xaxis_title="Days",
                    height=380,
                )
                st.plotly_chart(fig_rec, use_container_width=True)

        # Download
        if perf:
            st.download_button(
                "⬇ Download Asset Performance Data",
                data=perf_df.drop(columns=["color"]).to_csv(index=False),
                file_name="asset_performance.csv",
                mime="text/csv",
                key="dl_perf",
            )

    # ── Section 4: Milestones Table ───────────────────────────────────────────
    st.markdown("<div class='section-header'>Milestone Analysis</div>", unsafe_allow_html=True)

    if milestones:
        table_rows = []
        for date_str, label in milestones:
            try:
                ts = pd.Timestamp(date_str)
                row = {"Date": date_str, "Milestone": label}
                for asset_name, s in [("Oil Δ%", brent), ("S&P Δ%", sp500), ("Gold Δ%", gold)]:
                    if s is None:
                        row[asset_name] = None
                        continue
                    s_clean = s.dropna()
                    if len(s_clean) == 0:
                        row[asset_name] = None
                        continue
                    baseline = s_clean.iloc[0]
                    closest_idx = s_clean.index.get_indexer([ts], method="nearest")[0]
                    if 0 <= closest_idx < len(s_clean):
                        milestone_val = s_clean.iloc[closest_idx]
                        row[asset_name] = round((milestone_val - baseline) / baseline * 100, 2) if baseline != 0 else None
                    else:
                        row[asset_name] = None
                table_rows.append(row)
            except Exception:
                pass

        if table_rows:
            milestone_df = pd.DataFrame(table_rows)
            st.dataframe(
                milestone_df,
                use_container_width=True,
                column_config={
                    "Date":      st.column_config.TextColumn("Date"),
                    "Milestone": st.column_config.TextColumn("Milestone"),
                    "Oil Δ%":   st.column_config.NumberColumn("Oil Δ%",  format="%.2f%%"),
                    "S&P Δ%":   st.column_config.NumberColumn("S&P Δ%",  format="%.2f%%"),
                    "Gold Δ%":  st.column_config.NumberColumn("Gold Δ%", format="%.2f%%"),
                },
                hide_index=True,
            )
            st.download_button(
                "⬇ Download Milestones Table",
                data=milestone_df.to_csv(index=False),
                file_name="milestones.csv",
                mime="text/csv",
                key="dl_milestones",
            )
    else:
        st.info("No milestones defined for this event. Select a preset event or add milestones.")

    st.markdown("""
    <div class='footer'>
        Data: FRED (Federal Reserve Bank of St. Louis) · Yahoo Finance · World Bank ·
        Caldara &amp; Iacoviello (2022) Geopolitical Risk Index<br>
        Built for academic purposes · GeoRisk Terminal v1.0
    </div>
    """, unsafe_allow_html=True)
