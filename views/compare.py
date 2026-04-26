import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go

from utils.styling import PLOTLY_DARK, COLORS, inject_css

# Historical reference data for preset events
# Values are approximate peak impacts over the event window (sourced from public records)
HISTORICAL = {
    "Russia-Ukraine War (2022)": {
        "oil_peak":     52,   # Brent peaked ~$130, ~52% above pre-war level
        "vix_peak":     68,   # VIX % change from pre-event baseline
        "gold_move":    12,   # Gold +12%
        "sp500_move":  -13,   # S&P 500 -13% in first 30d
        "usd_move":      5,   # DXY +5%
        "food_impact":  45,   # Wheat +45%
        "duration_mo":  24,
        "region":       "Europe",
        "color":        COLORS["series"][0],
    },
    "COVID-19 Pandemic (2020)": {
        "oil_peak":    -65,
        "vix_peak":    340,   # VIX went from ~15 to ~82
        "gold_move":    25,
        "sp500_move":  -34,
        "usd_move":      3,
        "food_impact":  10,
        "duration_mo":  18,
        "region":       "Global",
        "color":        COLORS["series"][1],
    },
    "9/11 Attacks (2001)": {
        "oil_peak":     -5,   # Oil actually fell (demand fear)
        "vix_peak":    185,   # VIX spiked dramatically
        "gold_move":     6,
        "sp500_move":  -12,
        "usd_move":      2,
        "food_impact":   3,
        "duration_mo":   3,
        "region":       "North America",
        "color":        COLORS["series"][2],
    },
    "Iraq War (2003)": {
        "oil_peak":     22,
        "vix_peak":     55,
        "gold_move":     8,
        "sp500_move":    8,   # Relief rally after uncertainty resolved
        "usd_move":     -4,
        "food_impact":   5,
        "duration_mo":   3,
        "region":       "Middle East",
        "color":        COLORS["series"][3],
    },
    "Gulf War (1990)": {
        "oil_peak":    110,   # Oil doubled at peak
        "vix_peak":     90,
        "gold_move":     4,
        "sp500_move":  -20,
        "usd_move":      6,
        "food_impact":  18,
        "duration_mo":   8,
        "region":       "Middle East",
        "color":        COLORS["series"][4],
    },
    "Israel-USA vs Iran War (2026)": {
        "oil_peak":     30,
        "vix_peak":     60,
        "gold_move":    10,
        "sp500_move":   -8,
        "usd_move":      3,
        "food_impact":  15,
        "duration_mo":   6,
        "region":       "Middle East",
        "color":        COLORS["series"][5],
    },
}

DIMENSIONS = {
    "oil_peak":    ("Oil Shock",      "% change in oil price (peak)"),
    "vix_peak":    ("Fear Spike",     "% change in VIX"),
    "gold_move":   ("Safe Haven",     "% move in gold"),
    "sp500_move":  ("Equity Impact",  "% move in S&P 500"),
    "usd_move":    ("USD Strength",   "% change in USD index"),
    "food_impact": ("Food Shock",     "% change in wheat/food prices"),
    "duration_mo": ("Duration",       "Event length in months"),
}


def _normalise(events_data):
    """Normalise each dimension to 0–100 scale across all events."""
    normed = {}
    for dim in DIMENSIONS:
        vals = [abs(d.get(dim, 0)) for d in events_data.values()]
        max_v = max(vals) if vals else 1
        for name, d in events_data.items():
            if name not in normed:
                normed[name] = {}
            normed[name][dim] = abs(d.get(dim, 0)) / max_v * 100 if max_v > 0 else 0
    return normed


def _insights(selected, current_name):
    if current_name not in selected or len(selected) < 2:
        return ""
    current = selected[current_name]
    others  = {k: v for k, v in selected.items() if k != current_name}

    lines = []

    # Oil comparison
    avg_oil = np.mean([v["oil_peak"] for v in others.values()])
    if abs(current["oil_peak"]) > abs(avg_oil) * 1.5:
        lines.append(
            f"Oil impact was unusually large ({current['oil_peak']:+.0f}% vs "
            f"{avg_oil:+.0f}% average for comparable events)."
        )
    elif abs(current["oil_peak"]) < abs(avg_oil) * 0.5:
        lines.append(
            f"Despite being a major conflict, the oil impact was modest compared to peers "
            f"({current['oil_peak']:+.0f}% vs {avg_oil:+.0f}% average)."
        )

    # VIX comparison
    avg_vix = np.mean([v["vix_peak"] for v in others.values()])
    if current["vix_peak"] > avg_vix * 1.5:
        lines.append(
            f"Financial fear was exceptionally high — VIX surged "
            f"{current['vix_peak']:.0f}% vs a {avg_vix:.0f}% average across compared events."
        )

    # Equity
    avg_eq = np.mean([v["sp500_move"] for v in others.values()])
    if current["sp500_move"] > 0 and avg_eq < 0:
        lines.append(
            f"Unusually, equities *rose* during this event (+{current['sp500_move']:.0f}%), "
            f"while other compared events saw average equity declines of {avg_eq:.0f}%."
        )

    # Duration
    avg_dur = np.mean([v["duration_mo"] for v in others.values()])
    if current["duration_mo"] > avg_dur * 2:
        lines.append(
            f"This event lasted significantly longer ({current['duration_mo']} months vs "
            f"{avg_dur:.0f} months average), prolonging its economic disruption."
        )

    if not lines:
        lines.append(
            "This event's market impact was broadly in line with comparable historical shocks "
            "across oil, volatility, equities, and duration."
        )

    return lines


def render(event):
    inject_css()

    current_name = event.get("name", "")

    # ── Header ────────────────────────────────────────────────────────────────
    st.markdown("""
    <div style="padding: 20px 0 4px 0;">
        <div style="font-size: 22px; font-weight: 700; color: #E2E8F0; margin-bottom: 4px;">
            Historical Context
        </div>
        <div style="font-size: 13px; color: #475569;">
            How does this shock compare to major geopolitical events of the past?
            Select events to overlay and find what makes this one unusual.
        </div>
    </div>
    """, unsafe_allow_html=True)

    st.markdown("<div style='height:16px'></div>", unsafe_allow_html=True)

    # ── Event selector ────────────────────────────────────────────────────────
    available = list(HISTORICAL.keys())
    defaults  = [current_name] if current_name in available else available[:2]
    # Always include current event
    if current_name in available and current_name not in defaults:
        defaults.insert(0, current_name)

    selected_names = st.multiselect(
        "Compare events",
        options=available,
        default=defaults[:3],
        key="compare_select",
    )

    if len(selected_names) < 2:
        st.info("Select at least 2 events to compare.")
        return

    selected = {k: HISTORICAL[k] for k in selected_names if k in HISTORICAL}
    normed   = _normalise(selected)

    # ── Radar chart ───────────────────────────────────────────────────────────
    st.markdown("<div class='section-header'>Event Fingerprint</div>", unsafe_allow_html=True)
    st.markdown("""
    <div style="font-size:12px; color:#475569; margin-bottom:14px;">
        Each axis represents a different dimension of impact, normalised so the worst historical
        case scores 100. A wider shape = a more severe event overall.
        Compare shapes to see which events share the same <em>type</em> of shock.
    </div>
    """, unsafe_allow_html=True)

    dim_labels = [DIMENSIONS[d][0] for d in DIMENSIONS]
    fig_radar  = go.Figure()

    for name, n_vals in normed.items():
        values = [n_vals[d] for d in DIMENSIONS]
        values += [values[0]]  # Close the polygon
        hist   = HISTORICAL[name]
        is_cur = name == current_name

        hex_color = hist["color"].lstrip("#")
        r, g, b = int(hex_color[0:2], 16), int(hex_color[2:4], 16), int(hex_color[4:6], 16)
        fill_alpha = 0.18 if is_cur else 0.07
        fig_radar.add_trace(go.Scatterpolar(
            r=values,
            theta=dim_labels + [dim_labels[0]],
            fill="toself",
            name=name,
            line=dict(color=hist["color"], width=3 if is_cur else 1.5),
            fillcolor=f"rgba({r},{g},{b},{fill_alpha})",
            opacity=1.0,
        ))

    fig_radar.update_layout(
        **PLOTLY_DARK,
        polar=dict(
            bgcolor="#0D1120",
            radialaxis=dict(
                visible=True, range=[0, 100],
                gridcolor="#1E2A3F", tickfont=dict(color="#475569", size=9),
                tickvals=[25, 50, 75, 100],
            ),
            angularaxis=dict(
                gridcolor="#1E2A3F",
                tickfont=dict(color="#94A3B8", size=11),
            ),
        ),
        height=480,
    )
    fig_radar.update_layout(legend=dict(orientation="h", yanchor="bottom", y=-0.15, xanchor="center", x=0.5,
                                        font=dict(size=11)))
    st.plotly_chart(fig_radar, use_container_width=True)

    # ── Metrics comparison table ───────────────────────────────────────────────
    st.markdown("<div class='section-header'>Side-by-Side Metrics</div>", unsafe_allow_html=True)
    st.markdown("""
    <div style="font-size:12px; color:#475569; margin-bottom:14px;">
        Raw impact numbers for each event. Positive = asset rose, negative = asset fell.
    </div>
    """, unsafe_allow_html=True)

    rows = []
    for dim, (dim_label, dim_desc) in DIMENSIONS.items():
        row = {"Metric": f"{dim_label}", "What it measures": dim_desc}
        for name in selected_names:
            val = HISTORICAL[name].get(dim, 0)
            unit = "mo" if dim == "duration_mo" else "%"
            sign = "+" if val > 0 else ""
            row[name[:25]] = f"{sign}{val}{unit}"
        rows.append(row)

    table_df = pd.DataFrame(rows)
    st.dataframe(table_df, use_container_width=True, hide_index=True)

    # ── Bar comparison ────────────────────────────────────────────────────────
    st.markdown("<div class='section-header'>Key Comparisons</div>", unsafe_allow_html=True)

    compare_dims = [
        ("oil_peak",    "Oil Price Shock (%)"),
        ("vix_peak",    "Fear Spike — VIX (%)"),
        ("sp500_move",  "Equity Impact (%)"),
        ("food_impact", "Food Price Shock (%)"),
    ]

    col1, col2 = st.columns(2)
    pairs = [(compare_dims[0], col1), (compare_dims[1], col2),
             (compare_dims[2], col1), (compare_dims[3], col2)]

    for (dim, dim_label), col in pairs:
        fig_bar = go.Figure(go.Bar(
            x=selected_names,
            y=[HISTORICAL[n].get(dim, 0) for n in selected_names],
            marker=dict(
                color=[HISTORICAL[n]["color"] for n in selected_names],
                line=dict(color="#0D1120", width=0.5),
            ),
            hovertemplate="<b>%{x}</b><br>" + dim_label + ": %{y:+.0f}%<extra></extra>",
            text=[f"{HISTORICAL[n].get(dim, 0):+.0f}%" for n in selected_names],
            textposition="outside",
            textfont=dict(color="#94A3B8", size=10),
        ))
        fig_bar.add_hline(y=0, line=dict(color="#334155", width=1))
        # Highlight current event
        if current_name in selected_names:
            idx = selected_names.index(current_name)
            fig_bar.add_shape(
                type="rect",
                x0=idx - 0.4, x1=idx + 0.4,
                y0=0, y1=1, yref="paper",
                fillcolor="rgba(99,102,241,0.08)", line=dict(color="#6366F1", width=1, dash="dot"),
            )
        fig_bar.update_layout(**PLOTLY_DARK, height=260, showlegend=False)
        fig_bar.update_layout(margin=dict(l=30, r=20, t=40, b=60))
        fig_bar.update_layout(title=dict(text=dim_label, font=dict(size=12, color="#64748B")))
        fig_bar.update_layout(xaxis=dict(tickfont=dict(size=9)))
        col.plotly_chart(fig_bar, use_container_width=True)

    # ── Auto insights ──────────────────────────────────────────────────────────
    if current_name in selected:
        insights = _insights(selected, current_name)
        if insights:
            st.markdown("<div class='section-header'>What Makes This Event Distinctive</div>",
                        unsafe_allow_html=True)
            bullets = "".join(
                f"<div style='display:flex; gap:10px; margin-bottom:10px;'>"
                f"<span style='color:{COLORS['primary']}; font-size:16px; line-height:1.4;'>›</span>"
                f"<span style='font-size:13px; color:#CBD5E1; line-height:1.65;'>{line}</span>"
                f"</div>"
                for line in insights
            )
            st.markdown(f"""
            <div style="background:#131929; border:1px solid #1E2A3F; border-radius:6px;
                        padding:18px 20px; margin-top:8px;">
                {bullets}
            </div>
            """, unsafe_allow_html=True)
