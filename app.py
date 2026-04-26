import streamlit as st
from datetime import datetime, date
from streamlit_option_menu import option_menu
from utils.styling import inject_css

# ── Page Config ──────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="GeoRisk Terminal",
    page_icon="🌍",
    layout="wide",
    initial_sidebar_state="expanded",
)

inject_css()

# ── Preset Events ─────────────────────────────────────────────────────────────
PRESET_EVENTS = {
    "Israel-USA vs Iran War (2026)": {
        "start": "2026-02-28",
        "end": "2026-04-12",
        "region": "Middle East",
        "tags": ["oil", "defense", "shipping", "Iran", "sanctions"],
        "description": "A military conflict between Israel and the United States against Iran, escalating decades of tensions over Iran's nuclear program and regional proxy warfare. The war triggered major oil price spikes, Strait of Hormuz disruptions, and sweeping new sanctions on Iranian energy exports.",
        "milestones": [
            ("2026-02-28", "War breaks out"),
        ]
    },
    "Russia-Ukraine War (2022)": {
        "start": "2022-01-01",
        "end": "2023-12-31",
        "region": "Europe",
        "tags": ["oil", "wheat", "gas", "sanctions"],
        "description": "Russia's full-scale invasion of Ukraine triggered sweeping Western sanctions, a European energy crisis, and a global food supply shock.",
        "milestones": [
            ("2022-02-24", "Invasion begins"),
            ("2022-03-08", "US bans Russian oil"),
            ("2022-06-01", "EU oil embargo"),
            ("2022-09-26", "Nord Stream sabotage"),
            ("2022-12-05", "G7 oil price cap"),
        ]
    },
    "COVID-19 Pandemic (2020)": {
        "start": "2020-01-01",
        "end": "2021-06-30",
        "region": "Global",
        "tags": ["oil", "equities", "supply chain", "all"],
        "description": "The COVID-19 pandemic caused the sharpest global economic contraction since WWII, collapsing oil demand and sending markets into freefall.",
        "milestones": [
            ("2020-01-30", "WHO emergency declared"),
            ("2020-03-11", "WHO declares pandemic"),
            ("2020-04-20", "WTI goes negative"),
            ("2020-03-23", "S&P 500 bottom"),
            ("2020-11-09", "Pfizer vaccine announced"),
        ]
    },
    "9/11 Attacks (2001)": {
        "start": "2001-08-01",
        "end": "2002-06-30",
        "region": "Global",
        "tags": ["markets", "defense", "travel"],
        "description": "The September 11 attacks triggered the largest single-day point drop in Dow Jones history and reshaped global security, trade, and aviation.",
        "milestones": [
            ("2001-09-11", "WTC & Pentagon attacks"),
            ("2001-09-17", "NYSE reopens, crash"),
            ("2001-10-07", "US invades Afghanistan"),
            ("2001-12-22", "Shoe bomber incident"),
        ]
    },
    "Iraq War (2003)": {
        "start": "2003-01-01",
        "end": "2003-12-31",
        "region": "Middle East",
        "tags": ["oil", "defense", "sanctions"],
        "description": "The US-led coalition invaded Iraq on March 20, 2003, toppling Saddam Hussein's regime. The war triggered a major GPR spike, oil price volatility, and reshaped the geopolitical order of the Middle East.",
        "milestones": [
            ("2003-03-20", "Invasion begins"),
            ("2003-04-09", "Baghdad falls"),
            ("2003-05-01", "Mission Accomplished"),
            ("2003-12-13", "Saddam Hussein captured"),
        ]
    },
    "Gulf War (1990)": {
        "start": "1990-07-01",
        "end": "1991-06-30",
        "region": "Middle East",
        "tags": ["oil", "defense"],
        "description": "Iraq's invasion of Kuwait triggered a UN coalition response. Oil prices spiked on supply fears before collapsing after swift coalition victory.",
        "milestones": [
            ("1990-08-02", "Iraq invades Kuwait"),
            ("1990-08-06", "UN sanctions on Iraq"),
            ("1991-01-17", "Desert Storm begins"),
            ("1991-02-28", "Ceasefire declared"),
        ]
    },
    "Custom Event": {
        "start": None,
        "end": None,
        "region": "Custom",
        "tags": [],
        "description": "",
        "milestones": []
    }
}

# ── Sidebar ───────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("""
    <div style='padding: 24px 4px 20px 4px;'>
        <div style='font-size: 18px; font-weight: 700; color: #E2E8F0; letter-spacing: 3px;
                    text-transform: uppercase; font-family: Inter, sans-serif;'>GeoRisk</div>
        <div style='height: 1px; background: linear-gradient(90deg, #6366F1 0%, transparent 80%);
                    margin-top: 8px; margin-bottom: 10px;'></div>
        <div style='font-size: 12px; color: #94A3B8; line-height: 1.6; font-weight: 400;'>
            A data visualization study of how geopolitical events
            transmit economic shocks across global markets, supply
            chains, and vulnerable populations.
        </div>
    </div>
    """, unsafe_allow_html=True)

    selected_event_name = st.selectbox(
        "Event",
        options=list(PRESET_EVENTS.keys()),
        index=0,
        key="event_selector"
    )

    event = PRESET_EVENTS[selected_event_name].copy()

    if selected_event_name == "Custom Event":
        custom_name = st.text_input("Event Name", value="My Custom Event")
        event["name"] = custom_name
        col1, col2 = st.columns(2)
        with col1:
            custom_start = st.date_input("Start Date", value=date(2022, 1, 1))
        with col2:
            custom_end = st.date_input("End Date", value=date(2023, 1, 1))
        event["start"] = str(custom_start)
        event["end"] = str(custom_end)
        event["description"] = st.text_area("Description", value="Custom geopolitical event analysis.")
    else:
        event["name"] = selected_event_name
        st.markdown(f"""
        <div style='margin: 10px 0 14px 0; padding: 12px 14px;
                    background: #131929; border: 1px solid #1E2A3F; border-radius: 5px;'>
            <div style='font-size: 11px; color: #CBD5E1; font-weight: 500; margin-bottom: 4px;'>
                {event['start']} &mdash; {event['end']}
            </div>
            <div style='font-size: 11px; color: #64748B;'>{event['region']}</div>
        </div>
        """, unsafe_allow_html=True)

    st.markdown("<div style='height:1px; background:#1E2A3F; margin: 8px 0 16px 0;'></div>",
                unsafe_allow_html=True)

    page = option_menu(
        menu_title=None,
        options=["Market Overview", "Shock Analysis", "Economic Cascade", "Global Exposure", "Event Comparison"],
        icons=["grid", "lightning-charge", "arrow-right-circle", "globe2", "clock-history"],
        default_index=0,
        styles={
            "container": {"padding": "0", "background-color": "transparent"},
            "icon": {"color": "#94A3B8", "font-size": "13px"},
            "nav-link": {
                "font-size": "13px",
                "text-align": "left",
                "padding": "9px 12px",
                "color": "#CBD5E1",
                "border-radius": "4px",
                "font-weight": "400",
            },
            "nav-link-selected": {
                "background-color": "#1E2A3F",
                "color": "#ffffff",
                "font-weight": "600",
            },
        },
    )


# ── Store session state ───────────────────────────────────────────────────────
st.session_state["event"] = event
st.session_state["event_name"] = selected_event_name
st.session_state["all_events"] = PRESET_EVENTS

# ── Page Routing ──────────────────────────────────────────────────────────────
if page == "Market Overview":
    from views.dashboard_new import render
    render(event)
elif page == "Shock Analysis":
    from views.shock import render
    render(event)
elif page == "Economic Cascade":
    from views.transmission import render
    render(event)
elif page == "Global Exposure":
    from views.impact import render
    render(event)
elif page == "Event Comparison":
    from views.compare import render
    render(event)
