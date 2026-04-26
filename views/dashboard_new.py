import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from datetime import date, timedelta

from utils.styling import PLOTLY_DARK, COLORS
from data.fetch_fred import get_fred_series_strict
from data.gpr_data import get_gpr_data


# ── Data fetchers ─────────────────────────────────────────────────────────────

@st.cache_data(ttl=3600)
def _fetch(series_id: str, name: str, start: str, end: str):
    return get_fred_series_strict(series_id, name, start, end)


@st.cache_data(ttl=3600)
def _fetch_yf(ticker: str, name: str, start: str, end: str):
    """Fetch a yfinance ticker. Returns (series, error)."""
    try:
        import yfinance as yf
        df = yf.download(ticker, start=start, end=end, auto_adjust=True, progress=False)
        if df is not None and len(df) > 5:
            s = df["Close"].squeeze().dropna()
            s.name = name
            return s, None
        return None, f"No data returned for {ticker} in the selected date range."
    except Exception as e:
        return None, f"Fetch failed for {ticker}: {e}"


# ── Shared chart helpers ──────────────────────────────────────────────────────

def _shade_and_legend(fig, window_start, event_start_str, event_end,
                      window_end, event_name, milestones, is_ongoing):
    """Apply background shading, milestone lines, and legend markers."""
    event_start = date.fromisoformat(event_start_str)

    pre_label  = f"Pre-event ({window_start.strftime('%b %Y')} – {event_start.strftime('%b %Y')})"
    post_label = f"Post-event ({event_end.strftime('%b %Y')} – {window_end.strftime('%b %Y')})"

    fig.add_vrect(
        x0=str(window_start), x1=event_start_str,
        fillcolor="rgba(0,212,255,0.05)", layer="below", line_width=0,
        annotation_text=window_start.strftime("%b %Y"),
        annotation_position="top left",
        annotation_font_color="#00d4ff", annotation_font_size=9,
    )
    fig.add_vrect(
        x0=event_start_str, x1=str(event_end),
        fillcolor="rgba(255,68,68,0.12)", layer="below", line_width=0,
        annotation_text=event_name,
        annotation_position="top left",
        annotation_font_color="#ff4444", annotation_font_size=10,
    )
    if not is_ongoing and window_end > event_end:
        fig.add_vrect(
            x0=str(event_end), x1=str(window_end),
            fillcolor="rgba(0,255,136,0.05)", layer="below", line_width=0,
            annotation_text=window_end.strftime("%b %Y"),
            annotation_position="top right",
            annotation_font_color="#00ff88", annotation_font_size=9,
        )

    for date_str, label in milestones:
        try:
            fig.add_vline(
                x=date_str, line_dash="dash", line_color="#ff4444", opacity=0.55,
                annotation_text=label, annotation_position="top",
                annotation_font_size=9, annotation_font_color="#ff4444",
            )
        except Exception:
            pass

    fig.add_trace(go.Scatter(
        x=[None], y=[None], mode="markers",
        marker=dict(size=10, color="rgba(255,68,68,0.4)", symbol="square"),
        name=f"Event period ({event_name})", showlegend=True,
    ))
    fig.add_trace(go.Scatter(
        x=[None], y=[None], mode="markers",
        marker=dict(size=10, color="rgba(0,212,255,0.3)", symbol="square"),
        name=pre_label, showlegend=True,
    ))
    if not is_ongoing and window_end > event_end:
        fig.add_trace(go.Scatter(
            x=[None], y=[None], mode="markers",
            marker=dict(size=10, color="rgba(0,255,136,0.3)", symbol="square"),
            name=post_label, showlegend=True,
        ))


def _date_controls(key_prefix, event_start, event_end, is_ongoing):
    """
    Date range pickers. Defaults to event_duration before/after.
    Returns (window_start, window_end) as date objects.
    """
    duration     = (event_end - event_start)
    default_start = event_start - duration
    default_end   = date.today() if is_ongoing else min(event_end + duration, date.today())

    col1, col2 = st.columns(2)
    with col1:
        window_start = st.date_input(
            "Window start", value=default_start,
            max_value=event_start,
            key=f"{key_prefix}_wstart",
        )
    with col2:
        if is_ongoing:
            st.date_input(
                "Window end", value=date.today(),
                disabled=True, key=f"{key_prefix}_wend",
                help="Disabled — event is still ongoing",
            )
            window_end = date.today()
        else:
            window_end = st.date_input(
                "Window end", value=default_end,
                min_value=event_end, max_value=date.today(),
                key=f"{key_prefix}_wend",
            )

    return window_start, window_end


def _impact_metric(col, label, s_event, pre_avg, prefix="$"):
    with col:
        if s_event is None or len(s_event) == 0:
            st.metric(label, "N/A")
            return
        p_avg     = s_event.mean()
        peak      = s_event.max()
        peak_date = s_event.idxmax().strftime("%b %d, %Y")
        fmt = f"{prefix}{p_avg:.2f}" if prefix == "$" else f"{p_avg:.2f}"
        if pre_avg:
            pct   = (p_avg - pre_avg) / pre_avg * 100
            delta = f"{pct:+.1f}% vs pre-event avg ({prefix}{pre_avg:.2f})"
        else:
            delta = None
        st.metric(label, fmt, delta)
        st.markdown(
            f"<div style='font-size:11px;color:#888;margin-top:-8px;'>"
            f"Peak: <b style='color:#ff6b35'>{prefix}{peak:.2f}</b> on {peak_date}"
            + "</div>", unsafe_allow_html=True,
        )


def _fmt_duration(d1: date, d2: date) -> str:
    days = abs((d2 - d1).days)
    if days < 14:
        return f"{days} day{'s' if days != 1 else ''}"
    elif days < 60:
        weeks = round(days / 7)
        return f"{weeks} week{'s' if weeks != 1 else ''}"
    else:
        months = round(days / 30.4)
        return f"{months} month{'s' if months != 1 else ''}"


def _clip(s, start_str, end):
    return s.loc[start_str:str(end)].dropna() if s is not None else None


def _pre_avg(s, window_start, event_start_str):
    if s is None:
        return None
    w = s.loc[str(window_start):event_start_str].dropna()
    return w.mean() if len(w) else None


# ── Main render ───────────────────────────────────────────────────────────────

def render(event):
    event_start_str = event.get("start")
    event_end_str   = event.get("end")
    event_name      = event.get("name", "Selected Event")
    milestones      = event.get("milestones", [])

    if not event_start_str:
        st.warning("No event selected. Pick one from the sidebar.")
        return

    event_start = date.fromisoformat(event_start_str)
    event_end   = date.fromisoformat(event_end_str) if event_end_str else date.today()
    is_ongoing  = event_end >= date.today()

    # ══════════════════════════════════════════════════════════════════════════
    # Section 0 — GPR Index with all events highlighted
    # ══════════════════════════════════════════════════════════════════════════
    st.markdown("<div class='section-header'>Geopolitical Risk Index — Historical Events</div>", unsafe_allow_html=True)
    st.caption("Caldara & Iacoviello GPR Index (1985–present). Each event is highlighted with its period shaded.")

    with st.spinner("Loading GPR data..."):
        gpr_df = get_gpr_data()

    if gpr_df is None:
        st.error("GPR data unavailable — source file could not be downloaded from matteoiacoviello.com.")
    else:
        gpr_col    = "GPR" if "GPR" in gpr_df.columns else gpr_df.columns[0]
        gpr_series = gpr_df[gpr_col].dropna()

        # Distinct colors per event (skip "Custom Event")
        EVENT_COLORS = [
            "#ff4444", "#4488ff", "#ffd700", "#a78bfa",
            "#00ff88", "#ff4488", "#00d4ff", "#ffffff",
        ]
        all_events = st.session_state.get("all_events", {})
        named_events = [
            (name, meta) for name, meta in all_events.items()
            if name != "Custom Event" and meta.get("start") and meta.get("end")
        ]

        fig_gpr = go.Figure()

        # GPR line
        fig_gpr.add_trace(go.Scatter(
            x=gpr_series.index, y=gpr_series.values,
            mode="lines", name="GPR Index",
            line=dict(color=COLORS["secondary"], width=1.2),
            fill="tozeroy", fillcolor="rgba(255,107,53,0.06)",
            hovertemplate="<b>GPR</b>: %{y:.1f}<extra></extra>",
        ))

        # One filled band per event (Scatter with fill, supports hover)
        y_max = float(gpr_series.max()) * 1.05
        for i, (name, meta) in enumerate(named_events):
            color_hex = EVENT_COLORS[i % len(EVENT_COLORS)]
            is_selected = (name == event_name)
            opacity = 0.30 if is_selected else 0.18
            r, g, b = int(color_hex[1:3], 16), int(color_hex[3:5], 16), int(color_hex[5:7], 16)

            xs = [meta["start"], meta["end"], meta["end"], meta["start"], meta["start"]]
            ys = [0, 0, y_max, y_max, 0]

            # Wrap long names at word boundaries for the hover tooltip
            wrapped = name.replace(" (", "<br>(")
            fig_gpr.add_trace(go.Scatter(
                x=xs, y=ys,
                fill="toself",
                fillcolor=f"rgba({r},{g},{b},{opacity})",
                line=dict(color=color_hex, width=2 if is_selected else 0),
                mode="lines",
                name=("▶ " if is_selected else "") + name,
                hovertemplate=f"<b>{wrapped}</b><br>{meta['start']} → {meta['end']}<extra></extra>",
                hoveron="fills",
                showlegend=True,
            ))

        gpr_layout = {**PLOTLY_DARK}
        gpr_layout["hovermode"] = "closest"
        gpr_layout["legend"] = dict(
            bgcolor="#12121e", bordercolor="#2a2a4a", borderwidth=1,
            font=dict(size=10),
        )
        fig_gpr.update_layout(
            **gpr_layout,
            title="Caldara-Iacoviello Geopolitical Risk Index (1985–Present)",
            xaxis_title="", yaxis_title="GPR Index",
            height=420,
        )
        st.plotly_chart(fig_gpr, use_container_width=True)
        st.caption("Source: Caldara & Iacoviello (2022) — matteoiacoviello.com")

        # ── Peak GPR by event — horizontal bar ───────────────────────────────
        event_peaks = []
        for i, (ev_name, meta) in enumerate(named_events):
            try:
                sl = gpr_series.loc[meta["start"]:meta["end"]].dropna()
                if len(sl) > 0:
                    event_peaks.append({
                        "name": ev_name,
                        "peak": float(sl.max()),
                        "color": EVENT_COLORS[i % len(EVENT_COLORS)],
                        "is_selected": ev_name == event_name,
                    })
            except Exception:
                pass

        if event_peaks:
            peaks_df = pd.DataFrame(event_peaks).sort_values("peak", ascending=True)
            fig_peaks = go.Figure(go.Bar(
                y=peaks_df["name"],
                x=peaks_df["peak"],
                orientation="h",
                marker_color=peaks_df["color"],
                marker_line_width=[2 if r else 0 for r in peaks_df["is_selected"]],
                marker_line_color="#ffffff",
                text=peaks_df["peak"].apply(lambda x: f"{x:.0f}"),
                textposition="outside",
                hovertemplate="<b>%{y}</b><br>Peak GPR: %{x:.1f}<extra></extra>",
            ))
            # Highlight selected event label
            fig_peaks.update_layout(
                **PLOTLY_DARK,
                title="Peak Geopolitical Risk Index by Event",
                xaxis_title="Peak GPR Value",
                height=300,
            )
            # Bold the selected event on the y-axis
            ticktext = [
                f"<b>▶ {r['name']}</b>" if r["is_selected"] else r["name"]
                for _, r in peaks_df.iterrows()
            ]
            fig_peaks.update_yaxes(tickmode="array", tickvals=list(peaks_df["name"]), ticktext=ticktext)
            st.plotly_chart(fig_peaks, use_container_width=True)

    st.divider()

    # ══════════════════════════════════════════════════════════════════════════
    # Section 1 — Oil Prices
    # ══════════════════════════════════════════════════════════════════════════
    st.markdown("<div class='section-header'>Oil Prices</div>", unsafe_allow_html=True)

    col_dates, col_series = st.columns([2, 3])
    with col_dates:
        oil_wstart, oil_wend = _date_controls("oil", event_start, event_end, is_ongoing)
    with col_series:
        show_oil = st.multiselect(
            "Series", options=["Brent", "WTI", "Spread (Brent − WTI)"],
            default=["Brent", "WTI"], key="oil_series",
        )

    with st.spinner("Fetching oil prices..."):
        brent, brent_err = _fetch("DCOILBRENTEU", "Brent Crude", str(oil_wstart), str(oil_wend))
        wti,   wti_err   = _fetch("DCOILWTICO",   "WTI Crude",   str(oil_wstart), str(oil_wend))

    if brent_err:
        st.error(f"**Brent Crude:** {brent_err}")
    if wti_err:
        st.error(f"**WTI Crude:** {wti_err}")

    if brent is not None or wti is not None:
        fig_oil = go.Figure()
        if "Brent" in show_oil and brent is not None:
            fig_oil.add_trace(go.Scatter(
                x=brent.index, y=brent.values, name="Brent Crude",
                line=dict(color=COLORS["green"], width=2),
                hovertemplate="<b>Brent</b>: $%{y:.2f}<extra></extra>",
            ))
        if "WTI" in show_oil and wti is not None:
            fig_oil.add_trace(go.Scatter(
                x=wti.index, y=wti.values, name="WTI Crude",
                line=dict(color=COLORS["red"], width=2),
                hovertemplate="<b>WTI</b>: $%{y:.2f}<extra></extra>",
            ))
        _shade_and_legend(fig_oil, oil_wstart, event_start_str, event_end,
                          oil_wend, event_name, milestones, is_ongoing)
        fig_oil.update_layout(
            **PLOTLY_DARK,
            title="Crude Oil Prices — Brent & WTI (USD/barrel)",
            yaxis_title="USD / barrel", height=500,
        )
        st.plotly_chart(fig_oil, use_container_width=True)
        st.caption("Source: FRED — Federal Reserve Bank of St. Louis")

        # ── Period average comparison — grouped bar ───────────────────────────
        _pre_dur  = _fmt_duration(oil_wstart, event_start)
        _post_dur = _fmt_duration(event_end, oil_wend)

        period_bar_data = []
        _period_defs = [
            (f"Pre-event ({_pre_dur})",  str(oil_wstart),  event_start_str),
            ("During event",              event_start_str,  str(event_end)),
        ]
        if not is_ongoing and oil_wend > event_end:
            _period_defs.append((f"Post-event ({_post_dur})", str(event_end), str(oil_wend)))

        for period_label, p0, p1 in _period_defs:
            for asset_name, series in [("Brent Crude", brent), ("WTI Crude", wti)]:
                if series is not None:
                    sl = series.loc[p0:p1].dropna()
                    if len(sl) > 0:
                        period_bar_data.append({"Period": period_label, "Asset": asset_name, "Avg": sl.mean()})

        if period_bar_data:
            period_df = pd.DataFrame(period_bar_data)
            _period_colors = {"Brent Crude": COLORS["green"], "WTI Crude": COLORS["red"]}

            col_bar_p, col_box_p = st.columns(2)

            with col_bar_p:
                fig_period = go.Figure()
                for asset in ["Brent Crude", "WTI Crude"]:
                    rows = period_df[period_df["Asset"] == asset]
                    if len(rows):
                        fig_period.add_trace(go.Bar(
                            name=asset,
                            x=rows["Period"],
                            y=rows["Avg"],
                            marker_color=_period_colors[asset],
                            text=rows["Avg"].apply(lambda v: f"${v:.1f}"),
                            textposition="outside",
                            hovertemplate=f"<b>{asset}</b> — %{{x}}<br>Avg: $%{{y:.2f}}/bbl<extra></extra>",
                        ))
                fig_period.update_layout(
                    **PLOTLY_DARK,
                    title="Average Oil Price by Period",
                    yaxis_title="USD / barrel",
                    barmode="group",
                    height=360,
                )
                st.plotly_chart(fig_period, use_container_width=True)

            with col_box_p:
                fig_oil_box = go.Figure()
                _oil_box_periods = [
                    (f"Pre-event ({_pre_dur})",  str(oil_wstart),  event_start_str),
                    ("During event",              event_start_str,  str(event_end)),
                ]
                if not is_ongoing and oil_wend > event_end:
                    _oil_box_periods.append((f"Post-event ({_post_dur})", str(event_end), str(oil_wend)))

                for asset_name, series, asset_color in [
                    ("Brent", brent, COLORS["green"]),
                    ("WTI",   wti,   COLORS["red"]),
                ]:
                    if series is None:
                        continue
                    x_vals, y_vals = [], []
                    for bp_label, bp0, bp1 in _oil_box_periods:
                        sl = series.loc[bp0:bp1].dropna()
                        if len(sl) >= 5:
                            x_vals.extend([bp_label] * len(sl))
                            y_vals.extend(sl.values.tolist())
                    if x_vals:
                        r, g, b = int(asset_color[1:3], 16), int(asset_color[3:5], 16), int(asset_color[5:7], 16)
                        fig_oil_box.add_trace(go.Box(
                            x=x_vals,
                            y=y_vals,
                            name=asset_name,
                            marker_color=asset_color,
                            line_color=asset_color,
                            fillcolor=f"rgba({r},{g},{b},0.15)",
                            boxpoints="outliers",
                            hovertemplate=f"<b>{asset_name}</b>: $%{{y:.2f}}<extra></extra>",
                        ))
                fig_oil_box.update_layout(
                    **PLOTLY_DARK,
                    title="Oil Price Distribution by Period",
                    yaxis_title="USD / barrel",
                    boxmode="group",
                    height=360,
                )
                st.plotly_chart(fig_oil_box, use_container_width=True)

        if "Spread (Brent − WTI)" in show_oil:
            if brent is None or wti is None:
                st.warning("Spread requires both Brent and WTI — skipped.")
            else:
                spread = (brent - wti).dropna()
                fig_spread = go.Figure()
                fig_spread.add_trace(go.Scatter(
                    x=spread.index, y=spread.values, name="Brent−WTI Spread",
                    line=dict(color=COLORS["gold"], width=2),
                    fill="tozeroy", fillcolor="rgba(255,215,0,0.07)",
                    hovertemplate="<b>Spread</b>: $%{y:.2f}<extra></extra>",
                ))
                fig_spread.add_hline(y=0, line_dash="dot", line_color="#555", opacity=0.8)
                _shade_and_legend(fig_spread, oil_wstart, event_start_str, event_end,
                                  oil_wend, event_name, milestones, is_ongoing)
                fig_spread.update_layout(
                    **PLOTLY_DARK,
                    title="Brent − WTI Spread (USD/barrel)",
                    yaxis_title="Spread (USD)", height=280,
                )
                st.plotly_chart(fig_spread, use_container_width=True)

    # ══════════════════════════════════════════════════════════════════════════
    # Section 1b — Inflation (CPI)
    # ══════════════════════════════════════════════════════════════════════════
    st.divider()
    st.markdown("<div class='section-header'>Inflation — CPI Impact</div>", unsafe_allow_html=True)

    # Fixed window: event_duration before event, up to event_end (or today)
    _cpi_duration   = event_end - event_start
    cpi_wstart      = event_start - _cpi_duration
    cpi_wend        = date.today() if is_ongoing else event_end
    cpi_fetch_start = cpi_wstart - timedelta(days=400)  # extra for YoY

    with st.spinner("Fetching CPI data..."):
        cpi_raw, cpi_err = _fetch("CPIAUCSL", "CPI", str(cpi_fetch_start), str(cpi_wend))

    if cpi_err:
        st.error(f"**CPI:** {cpi_err}")
    elif cpi_raw is not None:
        cpi_yoy     = cpi_raw.pct_change(12).dropna() * 100
        cpi_display = cpi_yoy.loc[str(cpi_wstart):str(cpi_wend)].dropna()

        if len(cpi_display) > 0:
            pre_cpi     = cpi_display.loc[:event_start_str].dropna()
            pre_avg_cpi = pre_cpi.mean() if len(pre_cpi) > 0 else None

            def _cpi_color(dt):
                s = str(dt)[:10]
                if s < event_start_str: return COLORS["secondary"]
                if s <= str(event_end): return COLORS["purple"]
                return COLORS["green"]

            # ── Period avg comparison — horizontal bar (full width) ───────────
            avg_rows = []
            for ap_label, ap0, ap1, ap_color in [
                ("Pre-event",    str(cpi_wstart),  event_start_str, COLORS["secondary"]),
                ("During event", event_start_str,  str(event_end),  COLORS["purple"]),
            ] + ([("Post-event", str(event_end), str(cpi_wend), COLORS["green"])] if not is_ongoing and cpi_wend > event_end else []):
                sl = cpi_display.loc[ap0:ap1].dropna()
                if len(sl) > 0:
                    avg_rows.append({"period": ap_label, "avg": sl.mean(), "color": ap_color})

            col_cpi_l, col_cpi_r = st.columns(2)

            # ── Chart 1 (left): US period avg ─────────────────────────────────
            with col_cpi_l:
                if avg_rows:
                    avg_df = pd.DataFrame(avg_rows)
                    fig_cpi_avg = go.Figure(go.Bar(
                        y=avg_df["period"],
                        x=avg_df["avg"],
                        orientation="h",
                        marker_color=avg_df["color"],
                        text=avg_df["avg"].apply(lambda x: f"{x:.2f}%"),
                        textposition="outside",
                        hovertemplate="<b>%{y}</b><br>Avg CPI YoY: %{x:.2f}%<extra></extra>",
                    ))
                    if pre_avg_cpi is not None:
                        fig_cpi_avg.add_vline(
                            x=pre_avg_cpi, line_dash="dot",
                            line_color=COLORS["secondary"], opacity=0.6,
                            annotation_text="Pre-event baseline",
                            annotation_position="top",
                            annotation_font_size=9, annotation_font_color=COLORS["secondary"],
                        )
                    fig_cpi_avg.update_yaxes(autorange="reversed")
                    fig_cpi_avg.update_layout(
                        **PLOTLY_DARK,
                        title="US — Avg Inflation by Period (YoY %)",
                        xaxis_title="Avg YoY %",
                        height=340,
                    )
                    st.plotly_chart(fig_cpi_avg, use_container_width=True)

            # ── Chart 2 (right): CPI by component during event ───────────────
            with col_cpi_r:
                CPI_COMPONENTS = {
                    "Headline CPI":        "CPIAUCSL",
                    "Energy":              "CPIENGSL",
                    "Food":                "CPIFABSL",
                    "Core (ex food/energy)": "CPILFESL",
                    "Shelter":             "CUSR0000SAH1",
                }
                comp_fetch_start = event_start - timedelta(days=400)
                comp_rows = []
                with st.spinner("Fetching CPI components..."):
                    for comp_label, sid in CPI_COMPONENTS.items():
                        s, _ = _fetch(sid, comp_label, str(comp_fetch_start), str(cpi_wend))
                        if s is not None and len(s) >= 13:
                            yoy = s.pct_change(12).dropna() * 100
                            evt_sl = yoy.loc[event_start_str:str(event_end)].dropna()
                            pre_sl = yoy.loc[str(comp_fetch_start):event_start_str].dropna()
                            if len(evt_sl) > 0:
                                comp_rows.append({
                                    "component": comp_label,
                                    "during":    evt_sl.mean(),
                                    "pre":       pre_sl.mean() if len(pre_sl) > 0 else 0,
                                })

                if comp_rows:
                    comp_df = pd.DataFrame(comp_rows).sort_values("during", ascending=True)
                    comp_colors = [
                        COLORS["series"][i % len(COLORS["series"])]
                        for i in range(len(comp_df))
                    ]
                    fig_comp = go.Figure(go.Bar(
                        y=comp_df["component"],
                        x=comp_df["during"],
                        orientation="h",
                        marker_color=comp_colors,
                        text=comp_df["during"].apply(lambda x: f"{x:.1f}%"),
                        textposition="outside",
                        hovertemplate="<b>%{y}</b><br>Avg YoY during event: %{x:.2f}%<extra></extra>",
                    ))
                    fig_comp.update_layout(
                        **PLOTLY_DARK,
                        title="Which Components Drove Inflation?",
                        xaxis_title="Avg CPI YoY % (during event)",
                        height=340,
                    )
                    st.plotly_chart(fig_comp, use_container_width=True)
                    st.caption("Source: FRED — BLS CPI component series")
                else:
                    st.error("CPI component data unavailable.")

    # ══════════════════════════════════════════════════════════════════════════
    # Section 2 — Market Fear vs Safe Haven Demand
    # ══════════════════════════════════════════════════════════════════════════
    st.divider()
    st.markdown("<div class='section-header'>Market Fear vs Safe Haven Demand</div>", unsafe_allow_html=True)
    st.caption("VIX measures market fear (higher = more panic). USD Index (UUP) as safe haven — rises when investors flee to dollars.")

    haven_choice  = "USD Index (UUP)"
    haven_ticker  = "UUP"
    haven_color   = COLORS["green"]  # green (#00ff88)
    haven_prefix  = "$"
    haven_fmt     = ".2f"

    fh_wstart, fh_wend = _date_controls("fh", event_start, event_end, is_ongoing)

    with st.spinner("Fetching VIX and safe haven data..."):
        vix,   vix_err   = _fetch("VIXCLS", "VIX", str(fh_wstart), str(fh_wend))
        haven, haven_err = _fetch_yf(haven_ticker, haven_choice, str(fh_wstart), str(fh_wend))

    if vix_err:
        st.error(f"**Market Fear (VIX):** {vix_err}")
    if haven_err:
        st.error(f"**{haven_choice}:** {haven_err}")

    if vix is not None or haven is not None:
        fig_fh = make_subplots(specs=[[{"secondary_y": True}]])

        if vix is not None:
            fig_fh.add_trace(go.Scatter(
                x=vix.index, y=vix.values, name="VIX (Market Fear)",
                line=dict(color=COLORS["secondary"], width=2),
                hovertemplate="<b>VIX</b>: %{y:.2f}<extra></extra>",
            ), secondary_y=False)

        if haven is not None:
            fig_fh.add_trace(go.Scatter(
                x=haven.index, y=haven.values, name=f"{haven_choice} (Safe Haven)",
                line=dict(color=haven_color, width=2),
                hovertemplate=f"<b>{haven_choice}</b>: {haven_prefix}%{{y:{haven_fmt}}}<extra></extra>",
            ), secondary_y=True)

        if vix is not None:
            for level, label, color in [
                (20, "Elevated", "#666"),
                (30, "High fear", "#ff6b35"),
                (40, "Extreme",   "#ff4444"),
            ]:
                fig_fh.add_hline(
                    y=level, line_dash="dot", line_color=color, opacity=0.45,
                    annotation_text=label, annotation_position="left",
                    annotation_font_size=9, annotation_font_color=color,
                    secondary_y=False,
                )

        _shade_and_legend(fig_fh, fh_wstart, event_start_str, event_end,
                          fh_wend, event_name, milestones, is_ongoing)
        fig_fh.update_layout(
            **PLOTLY_DARK,
            title=f"Market Fear (VIX) vs Safe Haven Demand ({haven_choice})",
            height=480,
        )
        fig_fh.update_yaxes(
            title_text="VIX", secondary_y=False,
            gridcolor="#1a1a2e", linecolor="#2a2a4a",
            tickfont=dict(color=COLORS["secondary"]),
            title_font=dict(color=COLORS["secondary"]),
        )
        fig_fh.update_yaxes(
            title_text=haven_choice, secondary_y=True,
            gridcolor="#1a1a2e", linecolor="#2a2a4a",
            tickfont=dict(color=haven_color),
            title_font=dict(color=haven_color),
        )
        st.plotly_chart(fig_fh, use_container_width=True)
        st.caption(f"Sources: FRED VIXCLS (CBOE) · Yahoo Finance {haven_ticker}")

        # ── VIX vs Safe Haven scatter — does fear track the safe haven? ─────────
        if vix is not None and haven is not None:

            _scatter_periods = [
                ("Pre-event",    str(fh_wstart),  event_start_str, COLORS["secondary"]),
                ("During event", event_start_str, str(event_end),  COLORS["green"]),
            ]
            if not is_ongoing and fh_wend > event_end:
                _scatter_periods.append(("Post-event", str(event_end), str(fh_wend), COLORS["purple"]))

            fig_scatter = go.Figure()
            all_joined = []
            for sp_label, sp0, sp1, sp_color in _scatter_periods:
                vix_sl   = vix.loc[sp0:sp1].dropna()
                haven_sl = haven.loc[sp0:sp1].dropna()
                joined   = vix_sl.to_frame("VIX").join(haven_sl.rename("Haven"), how="inner")
                if len(joined) >= 3:
                    r, g, b = int(sp_color[1:3], 16), int(sp_color[3:5], 16), int(sp_color[5:7], 16)
                    fig_scatter.add_trace(go.Scatter(
                        x=joined["VIX"],
                        y=joined["Haven"],
                        mode="markers",
                        name=sp_label,
                        marker=dict(
                            color=f"rgba({r},{g},{b},0.5)",
                            size=5,
                            line=dict(color=sp_color, width=0.5),
                        ),
                        hovertemplate=(
                            f"<b>{sp_label}</b><br>"
                            "VIX: %{x:.1f}<br>"
                            f"{haven_choice}: {haven_prefix}%{{y:.2f}}<extra></extra>"
                        ),
                    ))
                    all_joined.append(joined)

            # Single OLS trend line across all periods
            if all_joined:
                all_data = pd.concat(all_joined)
                coeffs   = np.polyfit(all_data["VIX"], all_data["Haven"], 1)
                x_line   = np.linspace(all_data["VIX"].min(), all_data["VIX"].max(), 100)
                y_line   = np.polyval(coeffs, x_line)
                corr     = all_data["VIX"].corr(all_data["Haven"])
                fig_scatter.add_trace(go.Scatter(
                    x=x_line,
                    y=y_line,
                    mode="lines",
                    name=f"Trend (r={corr:.2f})",
                    line=dict(color="#666666", width=2, dash="dash"),
                    hovertemplate=f"<b>Overall trend</b><br>r = {corr:.2f}<extra></extra>",
                ))

            fig_scatter.update_layout(
                **PLOTLY_DARK,
                title=dict(
                    text=(
                        f"VIX vs {haven_choice} — Daily Readings by Period"
                        "<br><sup style='color:#888'>Each dot is one trading day. Shows whether safe haven demand rises with fear — and how that relationship shifts across periods.</sup>"
                    ),
                ),
                xaxis_title="VIX (Market Fear)",
                yaxis_title=f"{haven_choice} Price ({haven_prefix})",
                height=380,
            )
            st.plotly_chart(fig_scatter, use_container_width=True)

        st.markdown("<div class='section-header'>Fear & Haven — Event Impact Summary</div>", unsafe_allow_html=True)
        cols = st.columns(2)
        _impact_metric(cols[0], "VIX (Market Fear)",
                       _clip(vix, event_start_str, event_end),
                       _pre_avg(vix, fh_wstart, event_start_str), prefix="")
        _impact_metric(cols[1], f"{haven_choice} (Safe Haven)",
                       _clip(haven, event_start_str, event_end),
                       _pre_avg(haven, fh_wstart, event_start_str), prefix=haven_prefix)


    # ══════════════════════════════════════════════════════════════════════════
    # Section 3 — Global Economic Impact
    # ══════════════════════════════════════════════════════════════════════════
    st.divider()
    st.markdown("<div class='section-header'>Global Economic Impact</div>", unsafe_allow_html=True)
    st.caption(
        "Regional equity markets and key sectors — all rebased to 100 at event start. "
        "Shows which parts of the global economy were hit hardest and which benefited."
    )

    geo_wstart, geo_wend = _date_controls("geo", event_start, event_end, is_ongoing)

    GLOBAL_ASSETS = {
        "S&P 500 (US)":        ("^GSPC",  COLORS["primary"]),
        "Europe (VGK)":        ("VGK",    COLORS["purple"]),
        "Emerging Mkts (EEM)": ("EEM",    COLORS["green"]),
        "Energy (XLE)":        ("XLE",    COLORS["secondary"]),
        "Defense (ITA)":       ("ITA",    "#ff4488"),
        "USD Index (UUP)":     ("UUP",    COLORS["primary"]),
    }

    with st.spinner("Fetching global market data..."):
        geo_data = {}
        geo_errors = {}
        for label, (ticker, _) in GLOBAL_ASSETS.items():
            s, err = _fetch_yf(ticker, label, str(geo_wstart), str(geo_wend))
            if err:
                geo_errors[label] = err
            else:
                geo_data[label] = s

    for label, err in geo_errors.items():
        st.error(f"**{label}:** {err}")

    if not geo_data:
        st.error("No global market data could be loaded.")
    else:
        # Rebase all series to 100 at event start
        rebased = {}
        for label, s in geo_data.items():
            s = s.dropna()
            # Find first value at or after event start to use as base
            event_slice = s.loc[event_start_str:]
            if len(event_slice) == 0:
                continue
            base = event_slice.iloc[0]
            if base != 0:
                rebased[label] = s / base * 100

        if rebased:
            fig_geo = go.Figure()
            for label, s in rebased.items():
                color = GLOBAL_ASSETS[label][1]
                fig_geo.add_trace(go.Scatter(
                    x=s.index, y=s.values, name=label,
                    line=dict(color=color, width=2),
                    hovertemplate=f"<b>{label}</b>: %{{y:.1f}}<extra></extra>",
                ))

            fig_geo.add_hline(y=100, line_dash="dot", line_color="#555", opacity=0.6,
                              annotation_text="Event start baseline",
                              annotation_font_size=9, annotation_font_color="#555",
                              annotation_position="right")

            _shade_and_legend(fig_geo, geo_wstart, event_start_str, event_end,
                              geo_wend, event_name, milestones, is_ongoing)
            fig_geo.update_layout(
                **PLOTLY_DARK,
                title="Regional Markets & Key Sectors — Rebased to 100 at Event Start",
                yaxis_title="Index (100 = event start)",
                height=520,
            )
            st.plotly_chart(fig_geo, use_container_width=True)
            st.caption("Source: Yahoo Finance — ^GSPC, VGK, EEM, XLE, ITA, UUP")

            # Winners & losers bar chart — % change during event period only
            st.markdown("<div class='section-header'>Global Impact — Event Period Performance</div>", unsafe_allow_html=True)

            event_perf = {}
            for label, s in geo_data.items():
                event_slice = s.loc[event_start_str:str(event_end)].dropna()
                if len(event_slice) >= 2:
                    pct = (event_slice.iloc[-1] - event_slice.iloc[0]) / event_slice.iloc[0] * 100
                    event_perf[label] = pct

            if event_perf:
                perf_df = pd.DataFrame({
                    "asset": list(event_perf.keys()),
                    "pct":   list(event_perf.values()),
                }).sort_values("pct")
                perf_df["color"] = perf_df["pct"].apply(
                    lambda x: COLORS["green"] if x >= 0 else COLORS["red"]
                )

                fig_bar = go.Figure(go.Bar(
                    y=perf_df["asset"],
                    x=perf_df["pct"],
                    orientation="h",
                    marker_color=perf_df["color"],
                    text=perf_df["pct"].apply(lambda x: f"{x:+.1f}%"),
                    textposition="outside",
                    hovertemplate="<b>%{y}</b>: %{x:+.1f}%<extra></extra>",
                ))
                fig_bar.add_vline(x=0, line_color="#444", line_width=1)
                fig_bar.update_layout(
                    **PLOTLY_DARK,
                    title=f"% Change During Event — {event_name}",
                    xaxis_title="% Change from Event Start",
                    height=340,
                )
                st.plotly_chart(fig_bar, use_container_width=True)
                st.caption("Source: Yahoo Finance — ^GSPC, VGK, EEM, XLE, ITA, UUP")

