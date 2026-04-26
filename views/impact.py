import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

from utils.styling import PLOTLY_DARK, COLORS, inject_css
from views.bystanders import (
    WHEAT_FROM_RU_UA, GAS_FROM_RU, OIL_FROM_ME, FERT_FROM_RU_BY,
    GDP_PER_CAPITA, REGION_COLORS, COMMODITY_SOURCES,
    _conflict_profile, _build_df,
)

REGION_COLOR_LIST = list(REGION_COLORS.values())


def _narrative(event, df):
    if df.empty:
        return ""

    top = df.iloc[0]
    top_country = top["country"]
    top_region  = top["region"]
    second      = df.iloc[1]["country"] if len(df) > 1 else ""
    n_africa    = len(df[df["region"] == "Africa"])
    n_asia      = len(df[df["region"] == "Asia"])

    name   = event.get("name", "this event")
    region = event.get("region", "")
    tags   = set(event.get("tags", []))

    if "oil" in tags or region == "Middle East":
        commodity_str = "oil prices"
        mechanism     = "which drives up transport costs, electricity, and manufacturing inputs globally"
    elif "wheat" in tags or "gas" in tags or region == "Europe":
        commodity_str = "wheat and energy prices"
        mechanism     = "which translates directly into food insecurity for import-dependent nations"
    else:
        commodity_str = "commodity prices"
        mechanism     = "rippling through supply chains worldwide"

    return (
        f"The **{name}** did not confine its economic damage to the countries directly involved. "
        f"By disrupting {commodity_str} — {mechanism} — it imposed a hidden tax on nations "
        f"thousands of miles from the conflict zone. "
        f"**{top_country}** and **{second}** rank as the most exposed, "
        f"combining high import dependency with limited economic buffer. "
        f"Of the 30 most-exposed nations, **{n_africa} are in Africa** and **{n_asia} in Asia** — "
        f"regions that neither caused the crisis nor have the fiscal capacity to absorb it."
    )


def _story_card(row, weights):
    details      = row.get("details", {})
    gdp          = GDP_PER_CAPITA.get(row["code"], 5000)
    region_color = REGION_COLORS.get(row["region"], "#888")
    score        = row["score_norm"]

    lines = []
    for commodity, pct in sorted(details.items(), key=lambda x: -x[1]):
        if weights.get(commodity, 0) > 0.05:
            source = COMMODITY_SOURCES.get(commodity, "")
            lines.append(f"<b>{pct}%</b> of {commodity} imports from {source}")

    detail_html = "<br>".join(lines) if lines else "Multiple import dependencies"

    bar_width = min(score, 100)
    return f"""
    <div style="background:#131929; border:1px solid #1E2A3F;
                border-left:3px solid {region_color};
                border-radius:6px; padding:14px 16px; margin-bottom:8px;">
        <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:8px;">
            <div style="font-size:14px; font-weight:600; color:#E2E8F0;">
                #{int(row['rank'])} &nbsp; {row['country']}
            </div>
            <div style="font-size:10px; color:{region_color}; background:#0D1120;
                        border:1px solid {region_color}33; border-radius:3px; padding:2px 8px;
                        text-transform:uppercase; letter-spacing:0.8px;">
                {row['region']}
            </div>
        </div>
        <div style="height:3px; background:#1E2A3F; border-radius:2px; margin-bottom:10px;">
            <div style="height:3px; width:{bar_width}%; background:{region_color};
                        border-radius:2px; transition:width 0.3s;"></div>
        </div>
        <div style="font-size:12px; color:#94A3B8; line-height:1.75;">{detail_html}</div>
        <div style="font-size:11px; color:#475569; margin-top:8px;">
            GDP/capita: <span style="color:#64748B;">${gdp:,}</span>
            &nbsp;·&nbsp;
            Vulnerability: <span style="color:{region_color}; font-weight:600;">{score:.0f}/100</span>
        </div>
    </div>
    """


def render(event):
    inject_css()

    event_name = event.get("name", "Selected Event")

    # ── Header ────────────────────────────────────────────────────────────────
    st.markdown(f"""
    <div style="padding: 20px 0 4px 0;">
        <div style="font-size: 22px; font-weight: 700; color: #E2E8F0; margin-bottom: 4px;">
            Who Bore the Cost
        </div>
        <div style="font-size: 13px; color: #475569;">
            Which countries paid the economic price of a conflict they had no part in.
        </div>
    </div>
    """, unsafe_allow_html=True)

    # ── Compute weights & vulnerability data ──────────────────────────────────
    weights = _conflict_profile(event)
    df      = _build_df(weights, shock=1.0)

    if df.empty:
        st.warning("No vulnerability data for this event configuration.")
        return

    # ── Narrative ─────────────────────────────────────────────────────────────
    st.markdown("<div style='height:16px'></div>", unsafe_allow_html=True)
    story = _narrative(event, df)
    st.markdown(f"""
    <div style="background:#131929; border:1px solid #1E2A3F; border-left:3px solid {COLORS['primary']};
                border-radius:6px; padding:18px 20px; margin-bottom:24px;
                font-size:14px; color:#CBD5E1; line-height:1.75;">
        {story}
    </div>
    """, unsafe_allow_html=True)

    # ── Controls ──────────────────────────────────────────────────────────────
    with st.expander("Adjust commodity weights & shock severity", expanded=False):
        st.caption("Weights determine which commodities drive the vulnerability score.")
        c1, c2, c3, c4 = st.columns(4)
        w_wheat = c1.slider("Wheat",      0.0, 1.0, round(weights["wheat"],      2), 0.05, key="imp_w")
        w_gas   = c2.slider("Gas",        0.0, 1.0, round(weights["gas"],        2), 0.05, key="imp_g")
        w_oil   = c3.slider("Oil",        0.0, 1.0, round(weights["oil"],        2), 0.05, key="imp_o")
        w_fert  = c4.slider("Fertilizer", 0.0, 1.0, round(weights["fertilizer"], 2), 0.05, key="imp_f")
        total   = w_wheat + w_gas + w_oil + w_fert
        if total > 0:
            weights = {"wheat": w_wheat/total, "gas": w_gas/total,
                       "oil": w_oil/total, "fertilizer": w_fert/total}
        shock = st.slider("Shock severity", 0.5, 3.0, 1.0, 0.1, key="imp_shock")
        df = _build_df(weights, shock)

    # ── World Map ─────────────────────────────────────────────────────────────
    st.markdown("<div class='section-header'>Vulnerability Map</div>", unsafe_allow_html=True)
    st.markdown("""
    <div style="font-size:12px; color:#475569; margin-bottom:14px;">
        Countries colored by their exposure to this event's commodity shocks,
        weighted by economic vulnerability (lower GDP per capita = harder hit per unit of shock).
    </div>
    """, unsafe_allow_html=True)

    fig_map = px.choropleth(
        df, locations="code", color="score_norm",
        hover_name="country",
        hover_data={"code": False, "score_norm": ":.1f", "region": True},
        color_continuous_scale=[[0.0, "#0D1120"], [0.25, "#131929"],
                                 [0.6, "#6366F1"], [1.0, "#EF4444"]],
        labels={"score_norm": "Vulnerability"},
    )
    fig_map.update_traces(
        hovertemplate="<b>%{hovertext}</b><br>Vulnerability: %{z:.1f}/100<extra></extra>",
    )
    fig_map.update_layout(
        **PLOTLY_DARK, height=420,
        coloraxis_colorbar=dict(
            title="Score", tickfont=dict(color="#64748B"),
            titlefont=dict(color="#64748B"), len=0.6,
        ),
        geo=dict(
            bgcolor="#0D1120", showframe=False,
            showcoastlines=True, coastlinecolor="#1E2A3F",
            showland=True, landcolor="#131929",
            showocean=True, oceancolor="#080C14",
            projection_type="natural earth",
        ),
    )
    st.plotly_chart(fig_map, use_container_width=True)

    # ── Top 15 bar chart — colored by region ─────────────────────────────────
    st.markdown("<div class='section-header'>Most Exposed Countries</div>", unsafe_allow_html=True)
    st.markdown("""
    <div style="font-size:12px; color:#475569; margin-bottom:14px;">
        Top 15 countries ranked by vulnerability score, colored by region.
    </div>
    """, unsafe_allow_html=True)

    top15 = df.head(15)
    fig_top = go.Figure()
    for region, r_color in REGION_COLORS.items():
        sub = top15[top15["region"] == region]
        if sub.empty:
            continue
        fig_top.add_trace(go.Bar(
            y=sub["country"], x=sub["score_norm"],
            name=region,
            orientation="h",
            marker=dict(color=r_color, line=dict(color="#0D1120", width=0.5)),
            text=sub["score_norm"].apply(lambda x: f"{x:.0f}"),
            textposition="outside",
            textfont=dict(color="#94A3B8", size=10),
            hovertemplate=f"<b>%{{y}}</b><br>{region}<br>Vulnerability: %{{x:.1f}}/100<extra></extra>",
        ))
    fig_top.update_layout(**PLOTLY_DARK, height=420, xaxis_title="Vulnerability Score (0–100)",
                          barmode="stack", showlegend=True)
    fig_top.update_layout(yaxis=dict(autorange="reversed", categoryorder="total ascending"))
    fig_top.update_layout(legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1,
                                      font=dict(size=11)))
    st.plotly_chart(fig_top, use_container_width=True)

    # ── Country cards + scatter ────────────────────────────────────────────────
    col_cards, col_scatter = st.columns([1, 1])

    with col_cards:
        st.markdown("<div class='section-header'>Top 8 Exposed Countries</div>", unsafe_allow_html=True)
        for _, row in df.head(8).iterrows():
            st.markdown(_story_card(row, weights), unsafe_allow_html=True)

    with col_scatter:
        st.markdown("<div class='section-header'>Vulnerability vs. Wealth</div>", unsafe_allow_html=True)
        st.markdown("""
        <div style="font-size:12px; color:#475569; margin-bottom:14px;">
            The most dangerous combination is high import dependency (right side)
            and low income (bottom). Countries in the bottom-right quadrant
            face the highest risk of genuine hardship.
        </div>
        """, unsafe_allow_html=True)

        scatter_df = df.copy()
        scatter_df["gdp_pc"] = scatter_df["code"].map(GDP_PER_CAPITA).fillna(5000)
        scatter_df = scatter_df[scatter_df["score_norm"] > 5]

        fig_sc = go.Figure()
        for region, r_color in REGION_COLORS.items():
            sub = scatter_df[scatter_df["region"] == region]
            if sub.empty:
                continue
            fig_sc.add_trace(go.Scatter(
                x=sub["score_norm"], y=sub["gdp_pc"],
                mode="markers+text",
                name=region,
                text=sub["country"],
                textposition="top center",
                textfont=dict(size=9, color="#64748B"),
                marker=dict(
                    size=10, color=r_color, opacity=0.85,
                    line=dict(color="#0D1120", width=0.5),
                ),
                hovertemplate=(
                    "<b>%{text}</b><br>"
                    "Vulnerability: %{x:.1f}/100<br>"
                    "GDP/capita: $%{y:,}<extra></extra>"
                ),
            ))

        # Quadrant lines
        mid_x = scatter_df["score_norm"].median()
        mid_y = scatter_df["gdp_pc"].median()
        fig_sc.add_vline(x=mid_x, line=dict(color="#1E2A3F", dash="dot", width=1))
        fig_sc.add_hline(y=mid_y, line=dict(color="#1E2A3F", dash="dot", width=1))

        # Label danger quadrant
        fig_sc.add_annotation(
            x=scatter_df["score_norm"].max() * 0.9,
            y=scatter_df["gdp_pc"].min() * 1.3,
            text="Highest Risk",
            font=dict(size=9, color="#EF4444"),
            showarrow=False,
        )

        fig_sc.update_layout(
            **PLOTLY_DARK, height=520,
            xaxis_title="Vulnerability Score",
            yaxis_title="GDP per Capita (USD)",
            yaxis_type="log",
            showlegend=True,
        )
        fig_sc.update_layout(legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1,
                                         font=dict(size=10)))
        st.plotly_chart(fig_sc, use_container_width=True)

    # ── Regional summary ──────────────────────────────────────────────────────
    st.markdown("<div class='section-header'>Regional Breakdown</div>", unsafe_allow_html=True)

    region_summary = (
        df.groupby("region")["score_norm"]
        .agg(mean="mean", count="count")
        .reset_index()
        .sort_values("mean", ascending=False)
    )

    fig_reg = go.Figure(go.Bar(
        x=region_summary["region"],
        y=region_summary["mean"],
        marker=dict(
            color=[REGION_COLORS.get(r, "#888") for r in region_summary["region"]],
            line=dict(color="#0D1120", width=0.5),
        ),
        text=region_summary.apply(
            lambda r: f"{r['mean']:.0f} avg<br>{int(r['count'])} countries", axis=1
        ),
        textposition="outside",
        textfont=dict(color="#94A3B8", size=10),
        hovertemplate="<b>%{x}</b><br>Avg score: %{y:.1f}/100<extra></extra>",
    ))
    fig_reg.update_layout(
        **PLOTLY_DARK, height=280,
        yaxis_title="Average Vulnerability Score",
        xaxis_title="",
        showlegend=False,
    )
    st.plotly_chart(fig_reg, use_container_width=True)

    # ── CSV Export ────────────────────────────────────────────────────────────
    export_df = df[["rank", "country", "region", "score_norm"]].rename(
        columns={"score_norm": "vulnerability_score"}
    )
    st.download_button(
        "Download full vulnerability table (CSV)",
        export_df.to_csv(index=False),
        file_name=f"vulnerability_{event_name.replace(' ', '_')}.csv",
        mime="text/csv",
    )
