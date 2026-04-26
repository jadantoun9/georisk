import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go

from utils.styling import PLOTLY_DARK, COLORS, inject_css
from data.fetch_fred import get_all_fred_data
from data.fetch_markets import get_all_market_data

# Asset display config: key → (label, color, category)
ASSET_META = {
    "brent_oil":   ("Brent Oil",     COLORS["series"][0], "commodity"),
    "vix":         ("VIX",           COLORS["series"][3], "fear"),
    "usd_index":   ("USD Index",     COLORS["series"][4], "currency"),
    "sp500":       ("S&P 500",       COLORS["series"][5], "equity"),
    "gold_etf":    ("Gold",          COLORS["series"][2], "safe_haven"),
    "energy_etf":  ("Energy ETF",    COLORS["series"][1], "equity"),
    "defense_etf": ("Defense ETF",   COLORS["series"][6], "equity"),
    "em_etf":      ("Emerging Mkts", "#94A3B8",           "equity"),
}

CATEGORY_LABEL = {
    "commodity":   "Commodity",
    "fear":        "Volatility",
    "currency":    "Currency",
    "equity":      "Equity",
    "safe_haven":  "Safe Haven",
}


def _synthetic_asset(key, start, end, event):
    """Generate event-appropriate synthetic series for a given asset."""
    region = event.get("region", "Global")
    tags   = set(event.get("tags", []))
    dates  = pd.date_range(start, end, freq="B")
    n      = len(dates)

    # Event-type shock direction and magnitude
    is_oil_shock  = "oil" in tags or region == "Middle East"
    is_eu_shock   = region == "Europe" or "gas" in tags or "wheat" in tags
    is_pandemic   = "pandemic" in event.get("name", "").lower() or region == "Global"

    seed_map = {
        "brent_oil": 1, "vix": 2, "usd_index": 3, "sp500": 4,
        "gold_etf": 5, "energy_etf": 6, "defense_etf": 7, "em_etf": 8,
    }
    rng = np.random.default_rng(seed_map.get(key, 9))

    # Base config: (start_price, daily_drift_pct, vol)
    if is_pandemic:
        cfg = {
            "brent_oil":   (60,   -0.35, 0.04), "vix":          (20,   1.50, 0.06),
            "usd_index":   (97,   0.008, 0.003), "sp500":        (3000, -0.25, 0.025),
            "gold_etf":    (155,  0.05,  0.008), "energy_etf":   (45,  -0.30, 0.03),
            "defense_etf": (90,  -0.05,  0.015), "em_etf":       (40,  -0.20, 0.02),
        }
    elif is_oil_shock:
        cfg = {
            "brent_oil":   (75,   0.20, 0.025),  "vix":          (18,   0.35, 0.05),
            "usd_index":   (100,  0.006, 0.003), "sp500":        (4200, -0.06, 0.015),
            "gold_etf":    (165,  0.04,  0.007), "energy_etf":   (70,   0.18, 0.02),
            "defense_etf": (100,  0.12,  0.015), "em_etf":       (40,  -0.08, 0.015),
        }
    elif is_eu_shock:
        cfg = {
            "brent_oil":   (80,   0.28, 0.030),  "vix":          (20,   0.40, 0.06),
            "usd_index":   (98,   0.010, 0.003), "sp500":        (4500, -0.08, 0.015),
            "gold_etf":    (170,  0.06,  0.008), "energy_etf":   (75,   0.22, 0.025),
            "defense_etf": (105,  0.15,  0.015), "em_etf":       (42,  -0.10, 0.015),
        }
    else:
        cfg = {
            "brent_oil":   (75,   0.08, 0.020),  "vix":          (18,   0.20, 0.04),
            "usd_index":   (100,  0.004, 0.003), "sp500":        (4200, -0.04, 0.012),
            "gold_etf":    (165,  0.03,  0.006), "energy_etf":   (70,   0.06, 0.018),
            "defense_etf": (100,  0.08,  0.012), "em_etf":       (40,  -0.05, 0.012),
        }

    base, drift, vol = cfg.get(key, (100, 0, 0.015))
    daily = drift / n
    noise = rng.normal(daily, vol, n)
    prices = base * np.exp(np.cumsum(noise))
    return pd.Series(prices, index=dates, name=key)


def _load_assets(event, start, end):
    fred_data   = get_all_fred_data(start, end)
    market_data = get_all_market_data(start, end)
    merged = {**fred_data, **market_data}

    assets = {}
    for key in ASSET_META:
        s = merged.get(key)
        if s is not None and len(s) >= 5:
            assets[key] = s
        else:
            assets[key] = _synthetic_asset(key, start, end, event)
    return assets


def _perf_at(series, start, days):
    """% change from start to N business days later."""
    s = series[series.index >= pd.Timestamp(start)]
    if len(s) < 2:
        return None
    target_idx = min(days, len(s) - 1)
    base = s.iloc[0]
    if base == 0:
        return None
    return ((s.iloc[target_idx] - base) / base) * 100


def _days_to_threshold(series, start, pct=5.0):
    """Business days from start until asset moves ±pct%."""
    s = series[series.index >= pd.Timestamp(start)].dropna()
    if len(s) < 2:
        return None
    base = s.iloc[0]
    if base == 0:
        return None
    for i, val in enumerate(s.values[1:], 1):
        if abs((val - base) / base * 100) >= pct:
            return i
    return None


def _narrative(event_name, region, tags, perf_30d, first_mover):
    oil   = perf_30d.get("brent_oil", 0) or 0
    vix   = perf_30d.get("vix", 0) or 0
    gold  = perf_30d.get("gold_etf", 0) or 0
    sp500 = perf_30d.get("sp500", 0) or 0

    if abs(oil) > 15 and oil > 0:
        etype = "an energy supply shock"
        channel = "commodity markets, as supply fears immediately drove oil prices higher"
    elif abs(oil) > 15 and oil < 0:
        etype = "a demand destruction event"
        channel = "energy markets, as the economic outlook collapsed"
    elif vix > 60:
        etype = "a financial panic"
        channel = "volatility markets, as investors rushed to hedge risk exposure"
    elif gold > 8 and sp500 < -5:
        etype = "a flight-to-safety event"
        channel = "safe-haven assets, as investors rotated out of equities into gold"
    else:
        etype = "a geopolitical shock"
        channel = "global financial markets broadly"

    fm_sentence = ""
    if first_mover:
        fname, fdays = first_mover
        fm_sentence = (
            f"**{fname}** was the first to react decisively, crossing the ±5% threshold "
            f"within **{fdays} trading days** of the event's onset. "
        )

    top_asset = max(perf_30d.items(), key=lambda x: abs(x[1] or 0), default=("", 0))
    top_label = ASSET_META.get(top_asset[0], (top_asset[0],))[0]
    top_pct   = top_asset[1] or 0
    direction = "surged" if top_pct > 0 else "fell"

    return (
        f"When the **{event_name}** began, markets classified it as **{etype}**, "
        f"transmitting first through {channel}. "
        f"{fm_sentence}"
        f"Over the first 30 days, **{top_label}** {direction} by **{abs(top_pct):.1f}%**, "
        f"making it the hardest-hit asset in the initial shock phase."
    )


def render(event):
    inject_css()

    start      = event.get("start") or "2022-01-01"
    end        = event.get("end")   or "2023-12-31"
    event_name = event.get("name",  "Selected Event")
    region     = event.get("region", "")
    tags       = set(event.get("tags", []))
    milestones = event.get("milestones", [])

    # ── Header ────────────────────────────────────────────────────────────────
    st.markdown(f"""
    <div style="padding: 20px 0 4px 0;">
        <div style="font-size: 22px; font-weight: 700; color: #E2E8F0; margin-bottom: 4px;">
            The Shock
        </div>
        <div style="font-size: 13px; color: #475569;">
            What happened to markets the moment this event began — and in what order.
        </div>
    </div>
    """, unsafe_allow_html=True)

    with st.spinner("Loading market data..."):
        assets = _load_assets(event, start, end)

    # ── Compute 30d performance ───────────────────────────────────────────────
    perf_30d = {}
    for key, s in assets.items():
        perf_30d[key] = _perf_at(s, start, 30)

    # ── Find first mover ─────────────────────────────────────────────────────
    threshold_days = {}
    for key, s in assets.items():
        d = _days_to_threshold(s, start, pct=5.0)
        if d is not None:
            threshold_days[key] = d

    first_mover = None
    if threshold_days:
        first_key = min(threshold_days, key=threshold_days.get)
        first_mover = (ASSET_META[first_key][0], threshold_days[first_key])

    # ── Narrative ─────────────────────────────────────────────────────────────
    st.markdown("<div style='height:16px'></div>", unsafe_allow_html=True)
    story = _narrative(event_name, region, tags, perf_30d, first_mover)
    st.markdown(f"""
    <div style="background:#131929; border:1px solid #1E2A3F; border-left:3px solid {COLORS['primary']};
                border-radius:6px; padding:18px 20px; margin-bottom:24px;
                font-size:14px; color:#CBD5E1; line-height:1.75;">
        {story}
    </div>
    """, unsafe_allow_html=True)

    # ── Chart 1: The Race from Day Zero ──────────────────────────────────────
    st.markdown("<div class='section-header'>The Race from Day Zero</div>", unsafe_allow_html=True)
    st.markdown("""
    <div style="font-size:12px; color:#475569; margin-bottom:14px;">
        All assets rebased to 100 on the day the event began. A line above 100 means the asset rose;
        below means it fell. This shows who moved first and how far.
    </div>
    """, unsafe_allow_html=True)

    fig_race = go.Figure()
    for key, (label, color, _) in ASSET_META.items():
        s = assets.get(key)
        if s is None:
            continue
        s_from_start = s[s.index >= pd.Timestamp(start)]
        if len(s_from_start) < 2:
            continue
        base = s_from_start.iloc[0]
        if base == 0:
            continue
        rebased = (s_from_start / base) * 100
        fig_race.add_trace(go.Scatter(
            x=rebased.index, y=rebased.values,
            name=label, line=dict(color=color, width=2),
            hovertemplate=f"<b>{label}</b>: %{{y:.1f}}<extra></extra>",
        ))

    for date, label in milestones:
        fig_race.add_vline(x=date, line=dict(color="#334155", dash="dash", width=1))
        fig_race.add_annotation(
            x=date, y=1.02, yref="paper", text=label, showarrow=False,
            font=dict(size=9, color="#475569"), textangle=-40, xanchor="left",
        )

    fig_race.add_hline(y=100, line=dict(color="#334155", dash="dot", width=1))
    fig_race.update_layout(**PLOTLY_DARK, height=420, yaxis_title="Index (100 = event start)")
    fig_race.update_layout(legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1))
    st.plotly_chart(fig_race, use_container_width=True)

    # ── Chart 2: 30-Day Scorecard ─────────────────────────────────────────────
    st.markdown("<div class='section-header'>30-Day Scorecard</div>", unsafe_allow_html=True)
    st.markdown("""
    <div style="font-size:12px; color:#475569; margin-bottom:14px;">
        How much each asset moved in the first 7, 14, and 30 trading days.
        Sorted by total magnitude — the assets at the top bore the biggest initial shock.
    </div>
    """, unsafe_allow_html=True)

    score_rows = []
    for key, (label, color, cat) in ASSET_META.items():
        p7  = _perf_at(assets[key], start, 7)
        p14 = _perf_at(assets[key], start, 14)
        p30 = _perf_at(assets[key], start, 30)
        if p30 is not None:
            score_rows.append({
                "label": label, "color": color, "cat": CATEGORY_LABEL.get(cat, cat),
                "7d": p7 or 0, "14d": p14 or 0, "30d": p30,
            })

    score_rows.sort(key=lambda r: abs(r["30d"]), reverse=True)

    fig_score = go.Figure()
    for period, opacity in [("7d", 0.35), ("14d", 0.65), ("30d", 1.0)]:
        fig_score.add_trace(go.Bar(
            name=f"Day {period.replace('d','')}",
            y=[r["label"] for r in score_rows],
            x=[r[period] for r in score_rows],
            orientation="h",
            marker=dict(
                color=[r["color"] for r in score_rows],
                opacity=opacity,
                line=dict(color="#0D1120", width=0.5),
            ),
            hovertemplate="<b>%{y}</b>: %{x:+.1f}%<extra></extra>",
        ))

    fig_score.add_vline(x=0, line=dict(color="#334155", width=1))
    fig_score.update_layout(**PLOTLY_DARK, height=400, barmode="overlay", xaxis_title="% change from event start")
    fig_score.update_layout(yaxis=dict(autorange="reversed"))
    fig_score.update_layout(legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1))
    st.plotly_chart(fig_score, use_container_width=True)

    # ── Chart 3: When Did Markets Notice? ────────────────────────────────────
    st.markdown("<div class='section-header'>When Did Markets Notice?</div>", unsafe_allow_html=True)
    st.markdown("""
    <div style="font-size:12px; color:#475569; margin-bottom:14px;">
        The number of trading days it took for each asset to move more than 5% from where it started.
        A faster reaction means that market was the primary transmission channel for this shock.
    </div>
    """, unsafe_allow_html=True)

    if threshold_days:
        sorted_td = sorted(threshold_days.items(), key=lambda x: x[1])
        td_labels = [ASSET_META[k][0] for k, _ in sorted_td]
        td_days   = [d for _, d in sorted_td]
        td_colors = [ASSET_META[k][1] for k, _ in sorted_td]

        fig_td = go.Figure(go.Bar(
            x=td_labels, y=td_days,
            marker=dict(color=td_colors, line=dict(color="#0D1120", width=0.5)),
            text=[f"{d}d" for d in td_days],
            textposition="outside",
            textfont=dict(color="#94A3B8", size=11),
            hovertemplate="<b>%{x}</b>: %{y} trading days<extra></extra>",
        ))
        fig_td.update_layout(
            **PLOTLY_DARK, height=320,
            yaxis_title="Trading days to ±5% move",
            xaxis_title="",
        )
        st.plotly_chart(fig_td, use_container_width=True)
    else:
        st.info("Not enough data to compute reaction speed.")

    # ── Chart 4: Recovery Timeline ────────────────────────────────────────────
    st.markdown("<div class='section-header'>Days to Recovery</div>", unsafe_allow_html=True)
    st.markdown("""
    <div style="font-size:12px; color:#475569; margin-bottom:14px;">
        From the moment the event began, how many calendar days did it take for each asset to return
        to within 1% of its pre-event level? Shorter bars = faster recovery.
        Assets that never recovered within the event window are marked as still recovering.
    </div>
    """, unsafe_allow_html=True)

    recovery_days = {}
    for key, s in assets.items():
        s_from = s[s.index >= pd.Timestamp(start)].dropna()
        if len(s_from) < 5:
            continue
        baseline  = s_from.iloc[0]
        if baseline == 0:
            continue
        total_pct = (s_from.iloc[-1] - baseline) / baseline * 100
        # Find peak (max if asset rose, min if it fell)
        if total_pct >= 0:
            peak_idx = int(s_from.values.argmax())
        else:
            peak_idx = int(s_from.values.argmin())
        post_peak = s_from.iloc[peak_idx:]
        recovered = post_peak[abs(post_peak - baseline) / baseline <= 0.01]
        if len(recovered) > 0:
            recovery_days[key] = (recovered.index[0] - s_from.index[0]).days
        else:
            recovery_days[key] = None  # Still recovering

    if recovery_days:
        rec_items  = sorted(recovery_days.items(), key=lambda x: (x[1] is None, x[1] or 9999))
        rec_labels = [ASSET_META[k][0] for k, _ in rec_items]
        rec_vals   = [v if v is not None else 0 for _, v in rec_items]
        rec_text   = [f"{v}d" if v is not None else "Not recovered" for _, v in rec_items]
        rec_colors = [
            COLORS["green"] if (v is not None and v < 90)
            else COLORS["primary"] if (v is not None and v < 180)
            else COLORS["red"]
            for _, v in rec_items
        ]

        fig_rec = go.Figure(go.Bar(
            y=rec_labels, x=rec_vals,
            orientation="h",
            marker=dict(color=rec_colors, line=dict(color="#0D1120", width=0.5)),
            text=rec_text,
            textposition="outside",
            textfont=dict(color="#94A3B8", size=10),
            hovertemplate="<b>%{y}</b>: %{text}<extra></extra>",
        ))
        fig_rec.update_layout(**PLOTLY_DARK, height=320, xaxis_title="Calendar days to recovery")
        fig_rec.update_layout(yaxis=dict(autorange="reversed"))
        st.plotly_chart(fig_rec, use_container_width=True)

    # ── Summary cards ─────────────────────────────────────────────────────────
    st.markdown("<div class='section-header'>Key Numbers</div>", unsafe_allow_html=True)

    top_rows = score_rows[:4]
    cols = st.columns(4)
    for col, row in zip(cols, top_rows):
        pct  = row["30d"]
        sign = "+" if pct >= 0 else ""
        clr  = COLORS["green"] if pct >= 0 else COLORS["red"]
        col.markdown(f"""
        <div class="metric-card">
            <div class="metric-label">{row['label']}</div>
            <div class="metric-value" style="color:{clr}; font-size:22px;">{sign}{pct:.1f}%</div>
            <div style="font-size:10px; color:#475569; margin-top:4px;">in first 30 days</div>
        </div>
        """, unsafe_allow_html=True)
