import streamlit as st
import pandas as pd
import plotly.graph_objects as go

from utils.styling import PLOTLY_DARK, COLORS, inject_css
from data.fetch_fred import get_fred_series

SERIES_DEFS = {
    "nat_gas":    ("MHHNGSP",     "Natural Gas (Henry Hub)", COLORS["secondary"]),
    "fertilizer": ("PFERRNUSDM",  "Fertilizer (DAP)",        COLORS["green"]),
    "wheat":      ("PWHEAMTUSDM", "Wheat",                   COLORS["gold"]),
    "corn":       ("PMAIZMTUSDM", "Corn",                    "#ff9944"),
    "food_cpi":   ("CPIUFDSL",    "US Food CPI",             COLORS["pink"]),
}


def _sankey(event, multiplier):
    tags   = set(event.get("tags", []))
    region = event.get("region", "Global")
    name   = event.get("name",   "Event")

    is_ru_ua = region == "Europe" or any(t in tags for t in ["wheat", "gas"])
    is_me    = region == "Middle East" or "oil" in tags

    nodes = [
        "Geopolitical Event",   # 0
        "Energy Supply Shock",  # 1
        "Crop Supply Shock",    # 2
        "Fertilizer Surge",     # 3
        "Shipping Cost Surge",  # 4
        "Food Production Cost", # 5
        "Food Price Inflation", # 6
        "Import Bills Surge",   # 7
        "Food Insecurity ↑",    # 8
    ]
    node_colors = [
        "#ff4444", COLORS["secondary"], COLORS["gold"], COLORS["green"],
        "#ff9944", COLORS["purple"],    COLORS["pink"], COLORS["primary"], "#ff2222",
    ]

    links = [(0, 1, 35), (0, 4, 20)]

    if is_ru_ua:
        links += [
            (0, 2, 40),
            (1, 3, 30),
            (2, 6, 35),
            (2, 7, 20),
            (3, 5, 25),
            (5, 6, 20),
            (6, 8, 35),
        ]
    if is_me:
        links += [
            (1, 4, 20),
            (4, 7, 30),
            (1, 6, 25),
            (6, 8, 30),
        ]
    if not is_ru_ua and not is_me:
        links += [(1, 6, 25), (6, 8, 30)]

    links += [(7, 8, 30)]
    links = [(s, t, round(v * multiplier, 1)) for s, t, v in links]

    fig = go.Figure(go.Sankey(
        node=dict(
            pad=14, thickness=20,
            line=dict(color="#2a2a4a", width=0.5),
            label=nodes,
            color=node_colors,
        ),
        link=dict(
            source=[l[0] for l in links],
            target=[l[1] for l in links],
            value =[l[2] for l in links],
            color =["rgba(0,212,255,0.10)"] * len(links),
        ),
    ))
    fig.update_layout(
        **PLOTLY_DARK, height=430,
        title=dict(text=f"Economic Cascade — {name}", font=dict(size=13, color=COLORS["primary"])),
    )
    return fig


def render(event):
    inject_css()

    start = event.get("start") or "2020-01-01"
    end   = event.get("end")   or "2023-12-31"
    name  = event.get("name",  "Selected Event")

    st.markdown(f"""
    <div style="background:linear-gradient(135deg,#12121e 0%,#1a1a2e 100%);
                border:1px solid #2a2a4a; border-radius:10px; padding:20px; margin-bottom:20px;">
        <div style="font-size:20px; font-weight:800; color:{COLORS['gold']}; margin-bottom:8px;">
            🌾 Food vs Energy Cascade
        </div>
        <div style="font-size:13px; color:#aaa; line-height:1.75;">
            Geopolitical events rarely hit just one commodity. Energy shocks cascade into food systems
            via fertilizer costs, shipping disruptions, and crop supply failures — hitting populations
            that had no role in the conflict. This page traces that chain.
        </div>
    </div>
    """, unsafe_allow_html=True)

    # ── Sankey ────────────────────────────────────────────────────────────────
    st.markdown("<div class='section-header'>Cascade Mechanism</div>", unsafe_allow_html=True)

    col_s, _ = st.columns([2, 3])
    with col_s:
        shock = st.slider(
            "Shock Intensity Multiplier", 0.5, 3.0, 1.0, 0.1,
            help="Scale the cascade to model different conflict severities",
            key=f"fe_shock_{name}",
        )

    st.plotly_chart(_sankey(event, shock), use_container_width=True)

    # ── Fetch FRED data (18 months pre-start for lag analysis) ────────────────
    try:
        pre_start = (pd.Timestamp(start) - pd.DateOffset(months=18)).strftime("%Y-%m-%d")
    except Exception:
        pre_start = start

    with st.spinner("Fetching food & energy data from FRED..."):
        fetched = {}
        for key, (fred_id, label, color) in SERIES_DEFS.items():
            s = get_fred_series(fred_id, label, pre_start, end)
            if s is not None and len(s) > 0:
                fetched[key] = (s, label, color)

    if not fetched:
        st.warning("FRED data unavailable. Add a valid FRED_API_KEY to `.streamlit/secrets.toml`.")
        return

    # ── Price Timeline ────────────────────────────────────────────────────────
    st.markdown(
        "<div class='section-header'>Price Timeline — Normalized to Event Start (Base = 100)</div>",
        unsafe_allow_html=True,
    )

    fig_tl = go.Figure()
    for key, (s, label, color) in fetched.items():
        s_evt = s.loc[start:end]
        if len(s_evt) == 0:
            continue
        base = s_evt.iloc[0]
        if not base or pd.isna(base) or base == 0:
            continue
        rebased = (s_evt / base) * 100
        fig_tl.add_trace(go.Scatter(
            x=rebased.index, y=rebased.values,
            name=label, line=dict(color=color, width=2), mode="lines",
        ))

    fig_tl.add_hline(y=100, line=dict(color="#333355", dash="dash", width=1))
    fig_tl.update_layout(**PLOTLY_DARK, height=400, yaxis_title="Index (100 = event start)")
    fig_tl.update_layout(legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1))
    st.plotly_chart(fig_tl, use_container_width=True)

    # ── Lag Analysis ──────────────────────────────────────────────────────────
    has_gas  = "nat_gas"  in fetched
    has_food = "wheat"    in fetched or "food_cpi" in fetched

    if not (has_gas and has_food):
        return

    st.markdown(
        "<div class='section-header'>Lag Analysis — Does Gas Lead Food Prices?</div>",
        unsafe_allow_html=True,
    )
    st.markdown("""
    <div style="font-size:13px; color:#888; margin-bottom:14px; line-height:1.65;">
        Energy price shocks typically take 3–9 months to translate into food prices via fertilizer
        production cycles and crop seasons. Move the slider to find when the correlation peaks —
        the higher the correlation at a given lag, the more predictive gas prices were of food prices.
    </div>
    """, unsafe_allow_html=True)

    lag = st.slider(
        "Gas Price Lag (months)", 0, 18, 6,
        help="Shift gas prices forward by N months, then measure correlation with food prices",
        key=f"fe_lag_{name}",
    )

    gas_s, _, _          = fetched["nat_gas"]
    food_key             = "wheat" if "wheat" in fetched else "food_cpi"
    food_s, food_label, _ = fetched[food_key]

    gas_m  = gas_s.resample("MS").mean()
    food_m = food_s.resample("MS").mean()
    aligned = pd.DataFrame({"gas": gas_m.shift(lag), "food": food_m}).dropna()

    if len(aligned) < 6:
        st.info("Not enough overlapping data for lag analysis in this event window.")
        return

    corr = aligned["gas"].corr(aligned["food"])
    corr_color = (
        COLORS["green"]     if corr >  0.5 else
        COLORS["secondary"] if corr >  0   else
        COLORS["red"]
    )

    st.markdown(f"""
    <div style="display:inline-block; background:#12121e; border:1px solid {corr_color};
                border-radius:6px; padding:8px 18px; margin-bottom:14px;">
        <span style="color:#888; font-size:11px; letter-spacing:1.2px; text-transform:uppercase;">
            Pearson Correlation
        </span><br>
        <span style="color:{corr_color}; font-size:26px; font-weight:700;">{corr:+.3f}</span>
        <span style="color:#888; font-size:12px;"> &nbsp;gas (t−{lag}m) vs {food_label}</span>
    </div>
    """, unsafe_allow_html=True)

    fig_sc = go.Figure()
    fig_sc.add_trace(go.Scatter(
        x=aligned["gas"], y=aligned["food"],
        mode="markers",
        marker=dict(
            color=COLORS["primary"], size=9, opacity=0.75,
            line=dict(color="#2a2a4a", width=0.5),
        ),
        text=aligned.index.strftime("%Y-%m"),
        hovertemplate=(
            "<b>%{text}</b><br>"
            f"Gas (t−{lag}m): %{{x:.2f}}<br>"
            f"{food_label}: %{{y:.2f}}<extra></extra>"
        ),
    ))
    fig_sc.update_layout(
        **PLOTLY_DARK, height=350,
        xaxis_title=f"Natural Gas Price (lagged {lag} months)",
        yaxis_title=food_label,
    )
    st.plotly_chart(fig_sc, use_container_width=True)

    # Correlation sweep across all lags
    st.markdown(
        "<div class='section-header'>Correlation at Every Lag (0–18 months)</div>",
        unsafe_allow_html=True,
    )
    lags, corrs = [], []
    for l in range(0, 19):
        a = pd.DataFrame({"gas": gas_m.shift(l), "food": food_m}).dropna()
        if len(a) >= 4:
            lags.append(l)
            corrs.append(a["gas"].corr(a["food"]))

    if lags:
        bar_colors = [
            COLORS["green"] if c > 0.5 else COLORS["secondary"] if c > 0 else COLORS["red"]
            for c in corrs
        ]
        fig_sweep = go.Figure(go.Bar(
            x=lags, y=corrs,
            marker=dict(color=bar_colors, line=dict(color="#0d0d1a", width=0.5)),
            hovertemplate="Lag %{x}m → correlation: %{y:.3f}<extra></extra>",
        ))
        fig_sweep.add_vline(x=lag, line=dict(color="rgba(255,255,255,0.27)", dash="dash", width=1))
        fig_sweep.add_hline(y=0, line=dict(color="#333355", width=1))
        fig_sweep.update_layout(
            **PLOTLY_DARK, height=260,
            xaxis_title="Lag (months)",
            yaxis_title="Pearson r",
            showlegend=False,
        )
        st.plotly_chart(fig_sweep, use_container_width=True)
