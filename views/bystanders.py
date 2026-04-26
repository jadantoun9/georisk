import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

from utils.styling import PLOTLY_DARK, COLORS, inject_css

# ── Curated dependency data ────────────────────────────────────────────────────
# Sources: UN Comtrade, FAO, IEA (approximate pre-conflict figures)
# Format: ISO3 → (country_name, dependency_pct, region)

WHEAT_FROM_RU_UA = {   # % of wheat imports sourced from Russia + Ukraine
    "SOM": ("Somalia",       90, "Africa"),
    "ERI": ("Eritrea",       85, "Africa"),
    "EGY": ("Egypt",         80, "Africa"),
    "LBN": ("Lebanon",       78, "Middle East"),
    "LBY": ("Libya",         75, "Africa"),
    "SDN": ("Sudan",         70, "Africa"),
    "TZA": ("Tanzania",      68, "Africa"),
    "YEM": ("Yemen",         68, "Middle East"),
    "ARM": ("Armenia",       65, "Asia"),
    "GEO": ("Georgia",       63, "Asia"),
    "AZE": ("Azerbaijan",    60, "Asia"),
    "TUN": ("Tunisia",       58, "Africa"),
    "MAR": ("Morocco",       54, "Africa"),
    "CMR": ("Cameroon",      52, "Africa"),
    "SEN": ("Senegal",       50, "Africa"),
    "BGD": ("Bangladesh",    48, "Asia"),
    "KEN": ("Kenya",         46, "Africa"),
    "MOZ": ("Mozambique",    44, "Africa"),
    "IDN": ("Indonesia",     40, "Asia"),
    "JOR": ("Jordan",        38, "Middle East"),
    "PAK": ("Pakistan",      36, "Asia"),
    "NGA": ("Nigeria",       35, "Africa"),
    "ETH": ("Ethiopia",      34, "Africa"),
    "GHA": ("Ghana",         32, "Africa"),
    "PHL": ("Philippines",   28, "Asia"),
    "IRQ": ("Iraq",          25, "Middle East"),
    "LKA": ("Sri Lanka",     24, "Asia"),
    "VNM": ("Vietnam",       18, "Asia"),
}

GAS_FROM_RU = {   # % of natural gas imports from Russia (pre-2022)
    "MDA": ("Moldova",         100, "Europe"),
    "MKD": ("N. Macedonia",    100, "Europe"),
    "BIH": ("Bosnia",          100, "Europe"),
    "EST": ("Estonia",          93, "Europe"),
    "LVA": ("Latvia",           93, "Europe"),
    "LTU": ("Lithuania",        93, "Europe"),
    "SRB": ("Serbia",           89, "Europe"),
    "HUN": ("Hungary",          85, "Europe"),
    "SVK": ("Slovakia",         85, "Europe"),
    "AUT": ("Austria",          83, "Europe"),
    "BGR": ("Bulgaria",         79, "Europe"),
    "CZE": ("Czechia",          67, "Europe"),
    "FIN": ("Finland",          65, "Europe"),
    "DEU": ("Germany",          55, "Europe"),
    "POL": ("Poland",           45, "Europe"),
    "GRC": ("Greece",           45, "Europe"),
    "TUR": ("Turkey",           40, "Middle East"),
    "ITA": ("Italy",            43, "Europe"),
    "GEO": ("Georgia",          80, "Asia"),
    "ARM": ("Armenia",          80, "Asia"),
    "ROU": ("Romania",          22, "Europe"),
    "FRA": ("France",           17, "Europe"),
    "NLD": ("Netherlands",      15, "Europe"),
}

OIL_FROM_ME = {   # % of oil imports from Middle East
    "JPN": ("Japan",           90, "Asia"),
    "SGP": ("Singapore",       83, "Asia"),
    "KOR": ("South Korea",     72, "Asia"),
    "LKA": ("Sri Lanka",       70, "Asia"),
    "IND": ("India",           65, "Asia"),
    "BGD": ("Bangladesh",      62, "Asia"),
    "THA": ("Thailand",        60, "Asia"),
    "PAK": ("Pakistan",        55, "Asia"),
    "PHL": ("Philippines",     52, "Asia"),
    "KEN": ("Kenya",           50, "Africa"),
    "TZA": ("Tanzania",        48, "Africa"),
    "ETH": ("Ethiopia",        45, "Africa"),
    "VNM": ("Vietnam",         44, "Asia"),
    "CHN": ("China",           40, "Asia"),
    "GHA": ("Ghana",           38, "Africa"),
    "IDN": ("Indonesia",       35, "Asia"),
    "AUS": ("Australia",       33, "Oceania"),
    "NZL": ("New Zealand",     28, "Oceania"),
    "MYS": ("Malaysia",        28, "Asia"),
}

FERT_FROM_RU_BY = {   # % of fertilizer from Russia + Belarus
    "BRA": ("Brazil",          85, "Americas"),
    "ETH": ("Ethiopia",        62, "Africa"),
    "BGD": ("Bangladesh",      58, "Asia"),
    "KEN": ("Kenya",           56, "Africa"),
    "TZA": ("Tanzania",        54, "Africa"),
    "GHA": ("Ghana",           50, "Africa"),
    "PAK": ("Pakistan",        48, "Asia"),
    "MOZ": ("Mozambique",      48, "Africa"),
    "PHL": ("Philippines",     45, "Asia"),
    "IND": ("India",           44, "Asia"),
    "NGA": ("Nigeria",         42, "Africa"),
    "VNM": ("Vietnam",         40, "Asia"),
    "ARG": ("Argentina",       38, "Americas"),
    "IDN": ("Indonesia",       38, "Asia"),
    "USA": ("United States",   32, "Americas"),
    "AUS": ("Australia",       30, "Oceania"),
    "MAR": ("Morocco",         28, "Africa"),
    "EGY": ("Egypt",           25, "Africa"),
    "NZL": ("New Zealand",     24, "Oceania"),
}

GDP_PER_CAPITA = {
    "SOM": 300,  "ERI": 600,  "SDN": 750,  "ETH": 936,  "MOZ": 491,
    "TZA": 1070, "NGA": 2097, "GHA": 2199, "KEN": 1838, "CMR": 1428,
    "SEN": 1496, "BGD": 1969, "PAK": 1193, "LKA": 3682, "VNM": 2786,
    "IDN": 3870, "PHL": 3299, "IND": 1900, "LBN": 4137, "JOR": 4088,
    "IRQ": 4289, "YEM": 800,  "ARM": 4213, "GEO": 4237, "AZE": 4466,
    "MDA": 3386, "MKD": 6040, "BIH": 6007, "SRB": 7608, "BGR": 10234,
    "ROU": 12902,"HUN": 16149,"POL": 15694,"GRC": 18092,"SVK": 19488,
    "AUT": 48105,"FIN": 48781,"DEU": 46745,"FRA": 39907,"ITA": 31676,
    "NLD": 52331,"TUR": 8553, "MAR": 3204, "TUN": 3317, "LBY": 6573,
    "KOR": 31638,"JPN": 40048,"SGP": 59795,"CHN": 10500,"AUS": 51812,
    "NZL": 41945,"BRA": 6797, "ARG": 8433, "USA": 63544,"MYS": 10402,
    "THA": 7187, "EST": 23617,"LVA": 17621,"LTU": 19920,"EGY": 3548,
    "CZE": 22768,"LKA": 3682, "SGP": 59795,"GHA": 2199, "KEN": 1838,
}

REGION_COLORS = {
    "Africa":       COLORS["gold"],
    "Middle East":  COLORS["secondary"],
    "Asia":         COLORS["primary"],
    "Europe":       COLORS["purple"],
    "Americas":     COLORS["green"],
    "Oceania":      "#ffffff",
}

COMMODITY_SOURCES = {
    "wheat":      "Russia + Ukraine",
    "gas":        "Russia",
    "oil":        "Middle East",
    "fertilizer": "Russia + Belarus",
}


def _conflict_profile(event):
    tags   = set(event.get("tags", []))
    region = event.get("region", "")
    name   = event.get("name",   "")

    if region == "Europe" or "Ukraine" in name or "Russia" in name:
        w = {"wheat": 0.40, "gas": 0.35, "fertilizer": 0.25, "oil": 0.00}
    elif region == "Middle East":
        w = {"wheat": 0.10, "gas": 0.10, "fertilizer": 0.00, "oil": 0.80}
    elif region == "Global":
        w = {"wheat": 0.20, "gas": 0.15, "fertilizer": 0.10, "oil": 0.55}
    else:
        w = {"wheat": 0.25, "gas": 0.25, "fertilizer": 0.25, "oil": 0.25}

    if "wheat" in tags: w["wheat"] = max(w["wheat"], 0.40)
    if "gas"   in tags: w["gas"]   = max(w["gas"],   0.35)
    if "oil"   in tags: w["oil"]   = max(w["oil"],   0.50)

    total = sum(w.values())
    return {k: v / total for k, v in w.items()} if total else w


def _build_df(weights, shock):
    records = {}

    def add(dep_dict, commodity, weight):
        if weight < 0.01:
            return
        for code, (country, dep_pct, region) in dep_dict.items():
            if code not in records:
                records[code] = {
                    "country": country, "code": code, "region": region,
                    "score": 0.0, "details": {},
                }
            gdp          = GDP_PER_CAPITA.get(code, 8000)
            vuln_factor  = min(1.0, 3000 / max(gdp, 300))
            records[code]["score"] += weight * (dep_pct / 100) * (1 + vuln_factor) * shock * 100
            records[code]["details"][commodity] = dep_pct

    add(WHEAT_FROM_RU_UA, "wheat",      weights["wheat"])
    add(GAS_FROM_RU,      "gas",        weights["gas"])
    add(OIL_FROM_ME,      "oil",        weights["oil"])
    add(FERT_FROM_RU_BY,  "fertilizer", weights["fertilizer"])

    if not records:
        return pd.DataFrame()

    df = pd.DataFrame(list(records.values()))
    df = df.sort_values("score", ascending=False).reset_index(drop=True)
    df["rank"] = df.index + 1
    mx = df["score"].max()
    df["score_norm"] = ((df["score"] / mx * 100) if mx > 0 else 0).round(1)
    return df


def _story_card(row, weights):
    details = row["details"]
    lines   = []
    for commodity, pct in details.items():
        if weights.get(commodity, 0) > 0.05:
            source = COMMODITY_SOURCES[commodity]
            lines.append(f"<b>{pct}%</b> of {commodity} from {source}")

    detail_html  = "<br>".join(lines) if lines else "Multiple import dependencies"
    gdp          = GDP_PER_CAPITA.get(row["code"], 5000)
    region_color = REGION_COLORS.get(row["region"], "#888")

    return f"""
    <div style="background:linear-gradient(135deg,#12121e 0%,#1a1a2e 100%);
                border:1px solid #2a2a4a; border-left:3px solid {region_color};
                border-radius:8px; padding:14px 16px; margin-bottom:8px;">
        <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:6px;">
            <div style="font-size:15px; font-weight:700; color:#e0e0e0;">
                #{int(row['rank'])} &nbsp;{row['country']}
            </div>
            <div style="font-size:11px; color:{region_color}; background:#0d0d1a;
                        border:1px solid {region_color}44; border-radius:4px; padding:2px 8px;">
                {row['region']}
            </div>
        </div>
        <div style="font-size:12px; color:#aaa; line-height:1.75;">{detail_html}</div>
        <div style="font-size:11px; color:#555; margin-top:6px;">
            GDP/capita: ${gdp:,} &nbsp;·&nbsp;
            Vulnerability score:
            <span style="color:{region_color};">{row['score_norm']:.0f}/100</span>
        </div>
    </div>
    """


def render(event):
    inject_css()

    name    = event.get("name", "Selected Event")
    ev_slug = name.replace(" ", "_")

    st.markdown(f"""
    <div style="background:linear-gradient(135deg,#12121e 0%,#1a1a2e 100%);
                border:1px solid #2a2a4a; border-radius:10px; padding:20px; margin-bottom:20px;">
        <div style="font-size:20px; font-weight:800; color:{COLORS['secondary']}; margin-bottom:8px;">
            🌍 Innocent Bystanders
        </div>
        <div style="font-size:13px; color:#aaa; line-height:1.75;">
            Most geopolitical dashboards focus on the combatants. This page flips the lens:
            <b>which countries had no role in this conflict but got hit hardest?</b>
            Ranked by import dependency on the conflict region's key exports,
            weighted by economic vulnerability (poorer countries hurt more per unit of shock).
        </div>
    </div>
    """, unsafe_allow_html=True)

    # ── Controls ──────────────────────────────────────────────────────────────
    wd = _conflict_profile(event)

    with st.expander("Adjust Commodity Weights  (auto-set from event)", expanded=False):
        st.caption("Weights are normalized — increasing one reduces the others proportionally.")
        c1, c2, c3, c4 = st.columns(4)
        w_wheat = c1.slider("Wheat",       0.0, 1.0, round(wd["wheat"],       2), 0.05, key=f"by_w_{ev_slug}")
        w_gas   = c2.slider("Gas",         0.0, 1.0, round(wd["gas"],         2), 0.05, key=f"by_g_{ev_slug}")
        w_oil   = c3.slider("Oil",         0.0, 1.0, round(wd["oil"],         2), 0.05, key=f"by_o_{ev_slug}")
        w_fert  = c4.slider("Fertilizer",  0.0, 1.0, round(wd["fertilizer"],  2), 0.05, key=f"by_f_{ev_slug}")
        total_w = w_wheat + w_gas + w_oil + w_fert
        if total_w > 0:
            wd = {
                "wheat":      w_wheat / total_w,
                "gas":        w_gas   / total_w,
                "oil":        w_oil   / total_w,
                "fertilizer": w_fert  / total_w,
            }

    shock = st.slider(
        "Shock Severity Multiplier", 0.5, 3.0, 1.0, 0.1,
        help="Scale the conflict's intensity — 2× models a much worse scenario",
        key=f"by_shock_{ev_slug}",
    )

    df = _build_df(wd, shock)
    if df.empty:
        st.warning("No bystander data found for this event configuration.")
        return

    # ── Active commodity legend ────────────────────────────────────────────────
    active = [
        f"<span class='event-tag'>{c.capitalize()} ({wd[c]*100:.0f}%)</span>"
        for c in ["wheat", "gas", "oil", "fertilizer"] if wd.get(c, 0) > 0.05
    ]
    if active:
        st.markdown(
            "<div style='margin-bottom:14px;'><span style='color:#555; font-size:11px;'>SCORING: </span>"
            + " ".join(active) + "</div>",
            unsafe_allow_html=True,
        )

    # ── World Map ─────────────────────────────────────────────────────────────
    st.markdown("<div class='section-header'>Global Vulnerability Map</div>", unsafe_allow_html=True)

    fig_map = px.choropleth(
        df,
        locations="code",
        color="score_norm",
        hover_name="country",
        hover_data={"code": False, "score_norm": ":.1f", "region": True},
        color_continuous_scale=[
            [0.0, "#0d0d1a"],
            [0.2, "#1a1a3a"],
            [0.5, "#ff6b35"],
            [1.0, "#ff2222"],
        ],
        labels={"score_norm": "Vulnerability"},
    )
    fig_map.update_traces(
        hovertemplate="<b>%{hovertext}</b><br>Vulnerability: %{z:.1f}/100<extra></extra>",
    )
    fig_map.update_layout(
        **PLOTLY_DARK,
        height=440,
        coloraxis_colorbar=dict(
            title="Score",
            tickfont=dict(color="#aaa"),
            titlefont=dict(color="#aaa"),
            len=0.65,
        ),
        geo=dict(
            bgcolor="#0d0d1a",
            showframe=False,
            showcoastlines=True, coastlinecolor="#1a1a3a",
            showland=True,       landcolor="#12121e",
            showocean=True,      oceancolor="#080810",
            showlakes=False,
            projection_type="natural earth",
        ),
    )
    st.plotly_chart(fig_map, use_container_width=True)

    # ── Bar Chart: Top 15 ─────────────────────────────────────────────────────
    st.markdown(
        "<div class='section-header'>Top 15 Most Exposed Bystanders</div>",
        unsafe_allow_html=True,
    )

    top15       = df.head(15)
    bar_colors  = [REGION_COLORS.get(r, "#888") for r in top15["region"]]

    fig_bar = go.Figure(go.Bar(
        x=top15["score_norm"],
        y=top15["country"],
        orientation="h",
        marker=dict(color=bar_colors, line=dict(color="#0d0d1a", width=0.5)),
        text=top15["score_norm"].apply(lambda v: f"{v:.0f}"),
        textposition="outside",
        textfont=dict(color="#aaa", size=11),
        hovertemplate="<b>%{y}</b><br>Score: %{x:.1f}/100<extra></extra>",
    ))
    fig_bar.update_layout(**PLOTLY_DARK, height=420)
    fig_bar.update_layout(
        xaxis=dict(title="Vulnerability Score (0–100)", range=[0, 118]),
        yaxis=dict(autorange="reversed"),
    )
    st.plotly_chart(fig_bar, use_container_width=True)

    # ── Region breakdown ──────────────────────────────────────────────────────
    st.markdown(
        "<div class='section-header'>Regional Breakdown</div>",
        unsafe_allow_html=True,
    )
    region_avg = (
        df.groupby("region")["score_norm"]
        .agg(["mean", "count"])
        .rename(columns={"mean": "avg_score", "count": "n_countries"})
        .sort_values("avg_score", ascending=False)
        .reset_index()
    )
    fig_region = go.Figure(go.Bar(
        x=region_avg["region"],
        y=region_avg["avg_score"],
        marker=dict(
            color=[REGION_COLORS.get(r, "#888") for r in region_avg["region"]],
            line=dict(color="#0d0d1a", width=0.5),
        ),
        text=region_avg["avg_score"].apply(lambda v: f"{v:.1f}"),
        textposition="outside",
        textfont=dict(color="#aaa", size=11),
        customdata=region_avg["n_countries"],
        hovertemplate="<b>%{x}</b><br>Avg score: %{y:.1f}<br>Countries: %{customdata}<extra></extra>",
    ))
    fig_region.update_layout(
        **PLOTLY_DARK,
        height=280,
        yaxis_title="Avg Vulnerability Score",
        xaxis_title="",
        showlegend=False,
    )
    st.plotly_chart(fig_region, use_container_width=True)

    # ── Story Cards: Top 5 ────────────────────────────────────────────────────
    st.markdown(
        "<div class='section-header'>Country Profiles — Top 5 Bystanders</div>",
        unsafe_allow_html=True,
    )
    for _, row in df.head(5).iterrows():
        st.markdown(_story_card(row, wd), unsafe_allow_html=True)
