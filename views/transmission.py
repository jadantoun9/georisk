import streamlit as st
import pandas as pd
import plotly.graph_objects as go

from utils.styling import PLOTLY_DARK, COLORS, inject_css
from data.fetch_fred import get_fred_series

# FRED series for the cascade chain
CHAIN_SERIES = {
    "nat_gas":    ("MHHNGSP",     "Natural Gas",    COLORS["series"][1]),
    "oil":        ("DCOILBRENTEU","Brent Oil",       COLORS["series"][0]),
    "fertilizer": ("PFERRNUSDM",  "Fertilizer",      COLORS["series"][2]),
    "wheat":      ("PWHEAMTUSDM", "Wheat",           COLORS["series"][3]),
    "food_cpi":   ("CPIUFDSL",    "Food CPI (US)",   COLORS["series"][4]),
}

# How shocks typically travel depending on event type
CHANNEL_TEMPLATES = {
    "energy": {
        "headline": "Energy supply shock → cost-push inflation",
        "story": (
            "This was primarily an **energy supply shock**. "
            "When oil and gas supply is disrupted, the effects don't stop at the pump. "
            "Higher energy costs make fertilizer more expensive to produce, which raises the cost of growing food, "
            "which eventually shows up in supermarket prices — often 3 to 9 months later. "
            "The chart below traces that chain using real price data."
        ),
        "active": ["oil", "nat_gas", "fertilizer", "wheat", "food_cpi"],
    },
    "food": {
        "headline": "Agricultural supply shock → food insecurity",
        "story": (
            "This was primarily an **agricultural supply shock**. "
            "When a major grain-exporting region is destabilized, wheat and corn prices spike immediately — "
            "but the full impact on food inflation and import bills takes months to materialize. "
            "Countries that rely heavily on imports from the conflict region face the sharpest exposure."
        ),
        "active": ["wheat", "fertilizer", "food_cpi"],
    },
    "financial": {
        "headline": "Financial shock → commodity demand collapse",
        "story": (
            "This was primarily a **financial and demand shock**. "
            "Unlike supply-side disruptions, financial crises tend to *suppress* commodity prices initially — "
            "as economic activity collapses, demand for oil, gas, and even food inputs falls sharply. "
            "The transmission runs in the opposite direction: falling commodity prices eventually reach consumers, "
            "but the deflationary relief comes alongside job losses and credit contraction."
        ),
        "active": ["oil", "nat_gas", "wheat", "food_cpi"],
    },
    "generic": {
        "headline": "Geopolitical shock → broad commodity volatility",
        "story": (
            "This event created **broad commodity volatility**. "
            "Geopolitical uncertainty typically spikes energy and food prices simultaneously, "
            "as markets price in supply disruption risk even before any actual disruption occurs. "
            "The cascade from energy costs to food inflation typically takes 3–9 months to fully materialize."
        ),
        "active": ["oil", "nat_gas", "fertilizer", "wheat", "food_cpi"],
    },
}


def _classify(event):
    region = event.get("region", "")
    tags   = set(event.get("tags", []))
    name   = event.get("name", "").lower()

    if "pandemic" in name or "covid" in name:
        return "financial"
    if "oil" in tags and region == "Middle East":
        return "energy"
    if "wheat" in tags or "gas" in tags or region == "Europe":
        return "energy"
    if "oil" in tags:
        return "energy"
    return "generic"


def _sankey(event, shock_type, multiplier):
    name = event.get("name", "Event")

    if shock_type == "energy":
        nodes = ["Geopolitical Event", "Energy Supply Cut", "Oil Price Spike",
                 "Gas Price Spike", "Fertilizer Cost ↑", "Shipping Cost ↑",
                 "Food Production Cost ↑", "Food Price Inflation", "Import Bills Surge"]
        colors = ["#EF4444","#F97316","#FBBF24","#6366F1","#4ADE80","#14B8A6","#A855F7","#EC4899","#F87171"]
        links  = [
            (0,1,50), (1,2,40), (1,3,35), (1,5,20),
            (2,4,30), (3,4,25), (4,6,30), (5,7,20),
            (6,7,25), (7,8,40),
        ]
    elif shock_type == "food":
        nodes = ["Geopolitical Event", "Crop Supply Disruption", "Wheat Price Spike",
                 "Fertilizer Shortage", "Food Production Cost ↑", "Food Price Inflation", "Import Bills Surge"]
        colors = ["#EF4444","#FBBF24","#F97316","#4ADE80","#A855F7","#EC4899","#F87171"]
        links  = [
            (0,1,60), (1,2,50), (0,3,30), (3,4,25),
            (4,5,30), (2,5,40), (5,6,45),
        ]
    elif shock_type == "financial":
        nodes = ["Financial Shock", "Demand Collapse", "Oil Price Drop",
                 "Gas Price Drop", "Shipping Slowdown", "Food Price Deflation", "Trade Contraction"]
        colors = ["#EF4444","#F87171","#FBBF24","#6366F1","#14B8A6","#4ADE80","#94A3B8"]
        links  = [
            (0,1,60), (1,2,45), (1,3,35), (1,4,30),
            (2,5,30), (3,5,20), (4,6,25),
        ]
    else:
        nodes = ["Geopolitical Event", "Energy Uncertainty", "Oil Volatility",
                 "Fertilizer Prices ↑", "Shipping Disruption",
                 "Food Prices ↑", "Consumer Inflation"]
        colors = ["#EF4444","#F97316","#FBBF24","#4ADE80","#14B8A6","#EC4899","#F87171"]
        links  = [
            (0,1,50), (1,2,40), (1,4,25),
            (2,3,30), (3,5,25), (4,5,20), (5,6,40),
        ]

    scaled = [(s, t, round(v * multiplier, 1)) for s, t, v in links]

    fig = go.Figure(go.Sankey(
        node=dict(
            pad=16, thickness=18,
            line=dict(color="#1E2A3F", width=0.5),
            label=nodes, color=colors,
        ),
        link=dict(
            source=[l[0] for l in scaled],
            target=[l[1] for l in scaled],
            value =[l[2] for l in scaled],
            color =["rgba(99,102,241,0.08)"] * len(scaled),
        ),
    ))
    fig.update_layout(
        **PLOTLY_DARK, height=400,
        title=dict(text=f"Cascade Mechanism — {name}", font=dict(size=12, color="#64748B")),
    )
    return fig


def render(event):
    inject_css()

    start      = event.get("start") or "2020-01-01"
    end        = event.get("end")   or "2023-12-31"
    event_name = event.get("name",  "Selected Event")

    shock_type = _classify(event)
    template   = CHANNEL_TEMPLATES[shock_type]

    # ── Header ────────────────────────────────────────────────────────────────
    st.markdown(f"""
    <div style="padding: 20px 0 4px 0;">
        <div style="font-size: 22px; font-weight: 700; color: #E2E8F0; margin-bottom: 4px;">
            Transmission Channels
        </div>
        <div style="font-size: 13px; color: #475569;">
            How the initial shock travelled through the global economy and reached ordinary people.
        </div>
    </div>
    """, unsafe_allow_html=True)

    # ── Story narrative ───────────────────────────────────────────────────────
    st.markdown("<div style='height:16px'></div>", unsafe_allow_html=True)
    st.markdown(f"""
    <div style="background:#131929; border:1px solid #1E2A3F; border-left:3px solid {COLORS['primary']};
                border-radius:6px; padding:18px 20px; margin-bottom:24px;
                font-size:14px; color:#CBD5E1; line-height:1.75;">
        <div style="font-size:11px; color:#475569; text-transform:uppercase; letter-spacing:1.5px;
                    margin-bottom:8px; font-weight:600;">{template['headline']}</div>
        {template['story']}
    </div>
    """, unsafe_allow_html=True)

    # ── Sankey ────────────────────────────────────────────────────────────────
    st.markdown("<div class='section-header'>The Cascade Mechanism</div>", unsafe_allow_html=True)
    st.markdown("""
    <div style="font-size:12px; color:#475569; margin-bottom:14px;">
        Each node is an economic variable. The width of each flow represents its relative impact.
        Wider flows = stronger transmission. Move the intensity slider to model different shock severities.
    </div>
    """, unsafe_allow_html=True)

    col_ctrl, _ = st.columns([1, 2])
    with col_ctrl:
        intensity = st.slider(
            "Shock intensity", 0.5, 3.0, 1.0, 0.1,
            help="1.0 = historical average; 2.0 = severe shock",
            key="tx_intensity",
        )

    st.plotly_chart(_sankey(event, shock_type, intensity), use_container_width=True)

    # ── Price Cascade ─────────────────────────────────────────────────────────
    st.markdown("<div class='section-header'>The Price Cascade — Normalized to Event Start</div>",
                unsafe_allow_html=True)
    st.markdown("""
    <div style="font-size:12px; color:#475569; margin-bottom:14px;">
        All series rebased to 100 on the day the event began.
        Notice the <em>order</em> in which prices moved — energy leads, food follows.
        The gap between the lines shows how long the transmission took.
    </div>
    """, unsafe_allow_html=True)

    try:
        pre_start = (pd.Timestamp(start) - pd.DateOffset(months=6)).strftime("%Y-%m-%d")
    except Exception:
        pre_start = start

    active_keys = template["active"]

    with st.spinner("Fetching commodity price data..."):
        fetched = {}
        for key in active_keys:
            if key not in CHAIN_SERIES:
                continue
            fred_id, label, color = CHAIN_SERIES[key]
            s = get_fred_series(fred_id, label, pre_start, end)
            if s is not None and len(s) > 0:
                fetched[key] = (s, label, color)

    if not fetched:
        st.warning("Live commodity data unavailable — add a FRED API key to see real prices.")
    else:
        fig_cascade = go.Figure()

        # Pre-event shading
        fig_cascade.add_vrect(
            x0=pre_start, x1=start,
            fillcolor="#1E2A3F", opacity=0.3, layer="below", line_width=0,
        )
        fig_cascade.add_vline(x=start, line=dict(color="#475569", dash="dash", width=1))
        fig_cascade.add_annotation(
            x=start, y=1.04, yref="paper",
            text="Event starts", showarrow=False,
            font=dict(size=9, color="#475569"), xanchor="left",
        )

        for key, (s, label, color) in fetched.items():
            s_evt = s.loc[start:end]
            if len(s_evt) == 0:
                continue
            base = s_evt.iloc[0]
            if base == 0 or pd.isna(base):
                continue
            # Show 6 months pre-event context too
            s_full = s.loc[pre_start:end]
            base_full = s.loc[start:].iloc[0] if len(s.loc[start:]) > 0 else base
            rebased = (s_full / base_full) * 100
            fig_cascade.add_trace(go.Scatter(
                x=rebased.index, y=rebased.values,
                name=label, line=dict(color=color, width=2),
                hovertemplate=f"<b>{label}</b>: %{{y:.1f}}<extra></extra>",
            ))

        fig_cascade.add_hline(y=100, line=dict(color="#334155", dash="dot", width=1))
        fig_cascade.update_layout(**PLOTLY_DARK, height=400, yaxis_title="Index (100 = event start)")
        fig_cascade.update_layout(legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1))
        st.plotly_chart(fig_cascade, use_container_width=True)

        # ── Lag Analysis ──────────────────────────────────────────────────────
        has_energy = "nat_gas" in fetched or "oil" in fetched
        has_food   = "food_cpi" in fetched or "wheat" in fetched

        if has_energy and has_food:
            st.markdown("<div class='section-header'>The Lag — When Did Downstream Prices Follow?</div>",
                        unsafe_allow_html=True)
            st.markdown("""
            <div style="font-size:12px; color:#475569; margin-bottom:14px;">
                Energy shocks typically take 3–9 months to reach food prices, due to fertilizer production cycles,
                crop seasons, and supply chain delays. This chart finds the lag at which the correlation peaks —
                that's when the upstream shock was most predictive of downstream food inflation.
            </div>
            """, unsafe_allow_html=True)

            energy_key = "nat_gas" if "nat_gas" in fetched else "oil"
            food_key   = "food_cpi" if "food_cpi" in fetched else "wheat"
            energy_s, energy_label, _ = fetched[energy_key]
            food_s,   food_label,   _ = fetched[food_key]

            energy_m = energy_s.resample("MS").mean()
            food_m   = food_s.resample("MS").mean()

            lags, corrs = [], []
            for lag in range(0, 19):
                aligned = pd.DataFrame({"e": energy_m.shift(lag), "f": food_m}).dropna()
                if len(aligned) >= 4:
                    lags.append(lag)
                    corrs.append(aligned["e"].corr(aligned["f"]))

            if lags:
                best_lag  = lags[corrs.index(max(corrs, key=abs))] if corrs else 0
                best_corr = max(corrs, key=abs) if corrs else 0

                bar_colors = [
                    COLORS["green"] if c > 0.4 else COLORS["red"] if c < -0.4 else "#334155"
                    for c in corrs
                ]
                fig_lag = go.Figure(go.Bar(
                    x=lags, y=corrs,
                    marker=dict(color=bar_colors, line=dict(color="#0D1120", width=0.5)),
                    hovertemplate="Lag %{x}m → r = %{y:.3f}<extra></extra>",
                ))
                fig_lag.add_vline(x=best_lag, line=dict(color="#E2E8F0", dash="dash", width=1))
                fig_lag.add_annotation(
                    x=best_lag, y=1.05, yref="paper",
                    text=f"Peak at {best_lag}m (r={best_corr:.2f})",
                    showarrow=False, font=dict(size=10, color="#E2E8F0"),
                )
                fig_lag.update_layout(
                    **PLOTLY_DARK, height=260,
                    xaxis_title=f"{energy_label} lag (months)",
                    yaxis_title=f"Correlation with {food_label}",
                    showlegend=False,
                )
                st.plotly_chart(fig_lag, use_container_width=True)

                dir_word = "positively" if best_corr > 0 else "negatively"
                st.markdown(f"""
                <div style="background:#131929; border:1px solid #1E2A3F; border-radius:6px;
                            padding:14px 18px; font-size:13px; color:#94A3B8; line-height:1.65;">
                    The strongest relationship appears at a <b style="color:#E2E8F0;">{best_lag}-month lag</b>
                    (r = {best_corr:.2f}), meaning {energy_label} prices during this event were most
                    {dir_word} correlated with {food_label} approximately {best_lag} months later.
                    {"This confirms the typical energy-to-food transmission timeline." if 3 <= best_lag <= 9
                     else "This is " + ("faster" if best_lag < 3 else "slower") + " than the typical 3–9 month window."}
                </div>
                """, unsafe_allow_html=True)
