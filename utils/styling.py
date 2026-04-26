import streamlit as st


def inject_css():
    st.markdown("""
    <style>
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');

        * { font-family: 'Inter', sans-serif; }

        .stApp {
            background-color: #0B0F1A;
            color: #E2E8F0;
        }

        /* ── Sidebar ──────────────────────────────────────────────────── */
        [data-testid="stSidebar"] {
            background-color: #0D1120;
            border-right: 1px solid #1E2A3F;
        }
        [data-testid="stSidebar"] .stSelectbox label,
        [data-testid="stSidebar"] .stDateInput label,
        [data-testid="stSidebar"] .stTextInput label,
        [data-testid="stSidebar"] .stTextArea label {
            color: #64748B !important;
            font-size: 10px !important;
            text-transform: uppercase;
            letter-spacing: 1.2px;
            font-weight: 500;
        }
        [data-testid="stSidebar"] [data-testid="stSelectbox"] > div > div {
            background: #131929;
            border: 1px solid #1E2A3F;
            color: #E2E8F0;
            font-size: 13px;
        }

        /* ── Metric Cards ─────────────────────────────────────────────── */
        .metric-card {
            background: #131929;
            border: 1px solid #1E2A3F;
            border-top: 2px solid #6366F1;
            border-radius: 6px;
            padding: 16px 14px;
            text-align: center;
            margin-bottom: 8px;
        }
        .metric-value {
            font-size: 24px;
            font-weight: 600;
            color: #E2E8F0;
            font-family: 'Inter', monospace;
            letter-spacing: -0.5px;
        }
        .metric-label {
            font-size: 10px;
            color: #64748B;
            text-transform: uppercase;
            letter-spacing: 1.5px;
            margin-bottom: 6px;
            font-weight: 500;
        }
        .delta-up   { color: #4ADE80; font-size: 12px; font-weight: 600; }
        .delta-down { color: #F87171; font-size: 12px; font-weight: 600; }

        /* ── Section Headers ──────────────────────────────────────────── */
        .section-header {
            border-left: 2px solid #6366F1;
            padding-left: 10px;
            margin: 28px 0 14px 0;
            font-size: 11px;
            font-weight: 600;
            color: #94A3B8;
            text-transform: uppercase;
            letter-spacing: 2.5px;
        }

        /* ── Tags ─────────────────────────────────────────────────────── */
        .event-tag {
            display: inline-block;
            background: transparent;
            color: #64748B;
            border: 1px solid #1E2A3F;
            border-radius: 3px;
            padding: 2px 7px;
            font-size: 10px;
            margin: 2px;
            text-transform: uppercase;
            letter-spacing: 0.8px;
            font-weight: 500;
        }

        /* ── Footer ───────────────────────────────────────────────────── */
        .footer {
            text-align: center;
            color: #2D3748;
            font-size: 11px;
            padding: 20px 0;
            border-top: 1px solid #1E2A3F;
            margin-top: 48px;
        }

        /* ── General surfaces ─────────────────────────────────────────── */
        div[data-testid="stHorizontalBlock"] > div {
            background: transparent;
            border-radius: 6px;
        }

        button[data-testid="baseButton-secondary"] {
            background: transparent;
            border: 1px solid #1E2A3F;
            color: #94A3B8;
            font-size: 12px;
        }
        button[data-testid="baseButton-secondary"]:hover {
            border-color: #6366F1;
            color: #6366F1;
        }
    </style>
    """, unsafe_allow_html=True)


PLOTLY_DARK = dict(
    paper_bgcolor="#0D1120",
    plot_bgcolor="#0D1120",
    font=dict(color="#94A3B8", family="Inter, sans-serif", size=12),
    xaxis=dict(gridcolor="#1E2A3F", linecolor="#1E2A3F", showgrid=True, zeroline=False),
    yaxis=dict(gridcolor="#1E2A3F", linecolor="#1E2A3F", showgrid=True, zeroline=False),
    legend=dict(bgcolor="#131929", bordercolor="#1E2A3F", borderwidth=1, font=dict(size=11)),
    hovermode="x unified",
    hoverlabel=dict(bgcolor="#131929", bordercolor="#1E2A3F", font_color="#E2E8F0", font_size=12),
    margin=dict(l=50, r=20, t=40, b=40),
)

COLORS = {
    "primary":   "#6366F1",   # vivid indigo
    "secondary": "#F97316",   # vivid orange
    "green":     "#4ADE80",   # bright green
    "gold":      "#FBBF24",   # amber (only for gold price lines)
    "red":       "#F87171",   # soft red
    "purple":    "#A855F7",   # vivid purple
    "pink":      "#EC4899",   # hot pink
    "series":    ["#6366F1", "#F97316", "#4ADE80", "#EC4899", "#14B8A6", "#FBBF24", "#A855F7"],
}
