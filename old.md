# GeoRisk Terminal — Claude Code Build Prompt

> **A Streamlit-based Geopolitical Risk & Global Economic Impact Dashboard**
> This is a data visualization final project. It must look polished, professional, and be fully functional.

---

## CONCEPT

An event-agnostic geopolitical risk terminal. The user selects any geopolitical event (preset or custom), sets a date range, and the dashboard shows the economic ripple effects across global markets — oil, gold, shipping, currencies, equities, inflation — all overlaid on a geopolitical risk timeline.

Works for any event: a war, a pandemic, a sanctions regime, a trade dispute, anything.

---

## HOW TO BUILD THIS (READ BEFORE STARTING)

Build this in phases. Do not try to build everything at once.

**Phase 1** — Project scaffold + sidebar + navigation (no data, no charts)
**Phase 2** — Data layer only (all fetch functions + synthetic fallbacks)
**Phase 3** — Dashboard page (KPIs + charts one section at a time)
**Phase 4** — Event Explorer page
**Phase 5** — Country Exposure page
**Phase 6** — Markets Deep Dive page
**Phase 7** — Styling pass (CSS + plotly theme applied everywhere)
**Phase 8** — Polish (error handling, download buttons, spinners, footer)

---

## TECH STACK

- **Python 3.10+**
- **Streamlit** — UI framework (only this, no React or JS)
- **Plotly** — all charts (plotly.graph_objects + plotly.express)
- **pandas, numpy** — data manipulation
- **fredapi** — FRED economic data
- **yfinance** — market data
- **requests** — REST API calls
- **pydeck** — world map
- **streamlit-option-menu** — sidebar navigation

---

## FILE STRUCTURE

```
georisk_terminal/
├── app.py
├── pages/
│   ├── dashboard.py
│   ├── event_explorer.py
│   ├── country_exposure.py
│   └── markets.py
├── data/
│   ├── fetch_fred.py
│   ├── fetch_markets.py
│   ├── fetch_worldbank.py
│   └── gpr_data.py
├── utils/
│   ├── styling.py
│   └── helpers.py
├── requirements.txt
└── .streamlit/
    ├── config.toml
    └── secrets.toml        ← you create this manually, never commit it
```

---

## requirements.txt

```
streamlit>=1.32.0
plotly>=5.19.0
pandas>=2.0.0
numpy>=1.26.0
fredapi>=0.5.1
yfinance>=0.2.36
requests>=2.31.0
pydeck>=0.8.0
streamlit-option-menu>=0.3.12
openpyxl>=3.1.2
```

---

## .streamlit/config.toml

```toml
[theme]
base = "dark"
backgroundColor = "#0a0a0f"
secondaryBackgroundColor = "#12121e"
textColor = "#e0e0e0"
primaryColor = "#00d4ff"

[server]
headless = true
port = 8501
```

---

## .streamlit/secrets.toml (create manually, never commit)

```toml
FRED_API_KEY = "your_key_here"
NEWSAPI_KEY = "your_key_here"
```

Free FRED key: https://fred.stlouisfed.org/docs/api/api_key.html
Free NewsAPI key: https://newsapi.org

---

## PRESET EVENTS

Hardcode this dictionary and use it throughout the app:

```python
PRESET_EVENTS = {
    "Russia-Ukraine War (2022)": {
        "start": "2022-01-01",
        "end": "2023-12-31",
        "region": "Europe",
        "tags": ["oil", "wheat", "gas", "sanctions"],
        "description": "Russia's full-scale invasion of Ukraine triggered sweeping Western sanctions, a European energy crisis, and a global food supply shock.",
        "milestones": [
            ("2022-02-24", "Invasion begins"),
            ("2022-03-08", "US bans Russian oil imports"),
            ("2022-06-01", "EU partial oil embargo"),
            ("2022-09-26", "Nord Stream pipelines sabotaged"),
            ("2022-12-05", "G7 oil price cap implemented"),
        ]
    },
    "Strait of Hormuz Tensions (2019)": {
        "start": "2019-04-01",
        "end": "2019-12-31",
        "region": "Middle East",
        "tags": ["oil", "shipping", "Iran"],
        "description": "US reimposed sanctions on Iran and withdrew from JCPOA. Iran responded with attacks on tankers and drone strikes on Saudi Aramco facilities.",
        "milestones": [
            ("2019-05-12", "Tanker attacks near UAE"),
            ("2019-06-13", "Gulf of Oman tanker incident"),
            ("2019-07-04", "UK seizes Iranian tanker"),
            ("2019-09-14", "Aramco drone strike"),
        ]
    },
    "COVID-19 Pandemic (2020)": {
        "start": "2020-01-01",
        "end": "2021-06-30",
        "region": "Global",
        "tags": ["oil", "equities", "supply chain", "all"],
        "description": "The COVID-19 pandemic caused the sharpest global economic contraction since WWII, collapsing oil demand and sending markets into freefall.",
        "milestones": [
            ("2020-01-30", "WHO declares public health emergency"),
            ("2020-03-11", "WHO declares pandemic"),
            ("2020-04-20", "WTI oil goes negative (-$37/barrel)"),
            ("2020-03-23", "S&P 500 bottom"),
            ("2020-11-09", "Vaccine announced (Pfizer)"),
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
            ("1990-08-06", "UN imposes sanctions on Iraq"),
            ("1991-01-17", "Operation Desert Storm begins"),
            ("1991-02-28", "Ceasefire declared"),
        ]
    },
    "9/11 Attacks (2001)": {
        "start": "2001-08-01",
        "end": "2002-06-30",
        "region": "Global",
        "tags": ["markets", "defense", "travel"],
        "description": "The September 11 attacks triggered the largest single-day point drop in Dow Jones history and reshaped global security, trade, and aviation.",
        "milestones": [
            ("2001-09-11", "Attacks on WTC and Pentagon"),
            ("2001-09-17", "NYSE reopens, markets crash"),
            ("2001-10-07", "US invades Afghanistan"),
            ("2001-12-22", "Shoe bomber incident"),
        ]
    },
    "Iran Nuclear Deal Collapse (2018)": {
        "start": "2018-05-01",
        "end": "2019-06-30",
        "region": "Middle East",
        "tags": ["oil", "sanctions", "Iran"],
        "description": "Trump's withdrawal from the JCPOA reimposed maximum pressure sanctions on Iran, cutting its oil exports and raising Middle East tensions.",
        "milestones": [
            ("2018-05-08", "US withdraws from JCPOA"),
            ("2018-08-07", "First round of sanctions"),
            ("2018-11-05", "Oil sanctions reimposed"),
            ("2019-04-22", "US ends sanction waivers"),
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
```

---

## DATA SOURCES

### FRED API (fredapi library)

```python
from fredapi import Fred
fred = Fred(api_key=st.secrets.get("FRED_API_KEY", ""))

FRED_SERIES = {
    "brent_oil":     "DCOILBRENTEU",
    "wti_oil":       "DCOILWTICO",
    "gold":          "GOLDAMGBD228NLBM",
    "usd_index":     "DTWEXBGS",
    "vix":           "VIXCLS",
    "us_cpi":        "CPIAUCSL",
    "eur_usd":       "DEXUSEU",
    "jpy_usd":       "DEXJPUS",
    "gbp_usd":       "DEXUSUK",
    "cny_usd":       "DEXCHUS",
    "fed_funds":     "DFF",
    "us_10yr":       "DGS10",
}
```

### yfinance

```python
YFINANCE_TICKERS = {
    "sp500":         "^GSPC",
    "energy_etf":    "XLE",
    "gold_etf":      "GLD",
    "oil_etf":       "USO",
    "em_etf":        "EEM",
    "nat_gas":       "NG=F",
    "vix_etf":       "^VIX",
    "europe_etf":    "VGK",
    "defense_etf":   "ITA",
}
```

### World Bank API

Endpoint: `https://api.worldbank.org/v2/country/all/indicator/TM.VAL.FUEL.ZS.UN?format=json&per_page=300&date=2020`

This returns fuel imports as % of merchandise imports by country. Use for the choropleth map.

### Caldara-Iacoviello GPR Index

Download URL: `https://www.matteoiacoviello.com/gpr_files/data_gpr_export.xls`

Parse with: `pd.read_excel(url, sheet_name=0)`

Columns include: `date`, `GPRH` (historical), `GPR` (benchmark), `GPRT` (threats), `GPRA` (acts)

Cache this file locally after first download.

---

## SYNTHETIC DATA FALLBACK

If any API fails or key is missing, generate realistic synthetic data:

```python
def synthetic_series(name, start, end, base, volatility, trend=0):
    """Generate realistic synthetic price series using geometric Brownian motion."""
    dates = pd.date_range(start, end, freq='D')
    np.random.seed(42)
    returns = np.random.normal(trend/252, volatility/np.sqrt(252), len(dates))
    prices = base * np.exp(np.cumsum(returns))
    return pd.Series(prices, index=dates, name=name)

# Example defaults
SYNTHETIC_DEFAULTS = {
    "brent_oil":  {"base": 75,    "volatility": 0.30},
    "wti_oil":    {"base": 72,    "volatility": 0.32},
    "gold":       {"base": 1800,  "volatility": 0.15},
    "usd_index":  {"base": 100,   "volatility": 0.08},
    "vix":        {"base": 18,    "volatility": 0.60},
    "sp500":      {"base": 4000,  "volatility": 0.18},
}
```

---

## STYLING

### CSS (inject via st.markdown in utils/styling.py)

```python
def inject_css():
    st.markdown("""
    <style>
        .stApp { background-color: #0a0a0f; color: #e0e0e0; }
        
        .metric-card {
            background: linear-gradient(135deg, #12121e 0%, #1a1a2e 100%);
            border: 1px solid #2a2a4a;
            border-radius: 8px;
            padding: 16px;
            text-align: center;
            margin-bottom: 8px;
        }
        .metric-value { font-size: 26px; font-weight: 700; color: #00d4ff; font-family: monospace; }
        .metric-label { font-size: 11px; color: #888; text-transform: uppercase; letter-spacing: 1.5px; margin-bottom: 4px; }
        .delta-up   { color: #00ff88; font-size: 13px; }
        .delta-down { color: #ff4444; font-size: 13px; }
        
        .section-header {
            border-left: 3px solid #00d4ff;
            padding-left: 12px;
            margin: 24px 0 12px 0;
            font-size: 13px;
            font-weight: 600;
            color: #00d4ff;
            text-transform: uppercase;
            letter-spacing: 2px;
        }
        
        [data-testid="stSidebar"] {
            background-color: #080810;
            border-right: 1px solid #1a1a3a;
        }
        
        .event-tag {
            display: inline-block;
            background: #1a1a3a;
            color: #00d4ff;
            border: 1px solid #2a2a5a;
            border-radius: 4px;
            padding: 2px 8px;
            font-size: 11px;
            margin: 2px;
        }
        
        .footer {
            text-align: center;
            color: #444;
            font-size: 11px;
            padding: 20px 0;
            border-top: 1px solid #1a1a2e;
            margin-top: 40px;
        }
        
        div[data-testid="stHorizontalBlock"] > div {
            background: #0d0d1a;
            border-radius: 6px;
        }
    </style>
    """, unsafe_allow_html=True)
```

### Plotly Theme (define once in utils/styling.py, import everywhere)

```python
PLOTLY_DARK = dict(
    paper_bgcolor="#0d0d1a",
    plot_bgcolor="#0d0d1a",
    font=dict(color="#e0e0e0", family="Inter, monospace"),
    xaxis=dict(gridcolor="#1a1a2e", linecolor="#2a2a4a", showgrid=True),
    yaxis=dict(gridcolor="#1a1a2e", linecolor="#2a2a4a", showgrid=True),
    legend=dict(bgcolor="#12121e", bordercolor="#2a2a4a", borderwidth=1),
    hovermode="x unified",
    hoverlabel=dict(bgcolor="#1a1a2e", bordercolor="#2a2a4a", font_color="#e0e0e0"),
    margin=dict(l=50, r=20, t=40, b=40),
)

COLORS = {
    "primary":   "#00d4ff",
    "secondary": "#ff6b35",
    "green":     "#00ff88",
    "gold":      "#ffd700",
    "red":       "#ff4444",
    "purple":    "#a78bfa",
    "pink":      "#ff4488",
    "series":    ["#00d4ff", "#ff6b35", "#00ff88", "#ffd700", "#ff4488", "#a78bfa", "#ffffff"]
}
```

---

## PAGE SPECIFICATIONS

---

### app.py — Entry Point

- Set page config: wide layout, dark theme, title "GeoRisk Terminal", favicon 🌍
- Inject CSS from utils/styling.py
- Render sidebar:
  - Logo/title: "🌍 GeoRisk Terminal" in large bold text
  - Subtitle: "Geopolitical Risk · Global Markets"
  - Divider
  - Selectbox: "Select Event" (keys from PRESET_EVENTS)
  - If "Custom Event": show text_input for name + two date_input for start/end
  - Else: show event dates as read-only info, show tags as colored badges
  - Divider
  - Show a small "Live" indicator with last data refresh time
  - Navigation via streamlit-option-menu
- Store event config in st.session_state and pass to all pages

---

### pages/dashboard.py — Overview

**Section 1: KPI Row**

5 metric cards side by side using st.columns(5):
- Brent Crude Oil
- Gold Price
- VIX Index
- USD Index
- Baltic Dry Index (use yfinance BDI=F or synthetic)

Each card shows: current value, % change since event start, colored delta arrow.
Use custom HTML metric cards (not st.metric — it looks too plain).

**Section 2: GPR Index — Full Width**

- Plot the full GPR index from 1985 to today as a line chart
- Add a semi-transparent red rectangle over the selected event date range
- Add vertical dashed lines for each milestone in the event
- Annotate milestone lines with short labels
- Title: "Caldara-Iacoviello Geopolitical Risk Index (1985–Present)"
- Source annotation at bottom right

**Section 3: Two-column Charts**

Left — Oil Prices:
- Dual line: Brent + WTI over event period
- Fill area under Brent line with low-opacity blue
- Add event milestone markers as vertical lines

Right — Gold & Fear:
- Dual-axis: Gold (left y-axis, gold color) + VIX (right y-axis, red color)
- Title: "Safe Haven Demand vs. Market Fear"

**Section 4: Three-column Row**

Left — Currency Impact Heatmap:
- Bar chart showing % change of: EUR, JPY, GBP, CNY, SAR, RUB, TRY, INR, BRL, CAD vs USD during event
- Color bars: green if currency strengthened, red if weakened

Center — Shipping Costs:
- BDI line chart over event period
- Shade above/below average with different colors

Right — Inflation Comparison:
- Grouped bar chart: CPI % change for US, EU, UK, JP, CN pre/during/post event
- (Use FRED for US, use synthetic approximations for others or World Bank annual data)

**Section 5: Correlation Heatmap — Full Width**

- Compute pairwise Pearson correlation matrix for all series during event period
- Render with px.imshow, diverging colorscale "RdBu_r", range -1 to 1
- Title: "Asset Correlation Matrix During Event"
- Annotate cells with correlation values

---

### pages/event_explorer.py — Event Deep Dive

**Event Summary Card (full width)**

Show as styled HTML card:
- Event name (large)
- Date range + region
- Tags as colored badges
- Description paragraph

**Cascade Timeline — Full Width, Tall Chart**

Use plotly make_subplots(rows=5, cols=1, shared_xaxes=True):
- Row 1: GPR Index (line, filled area, color #ff6b35)
- Row 2: Brent Oil (line, filled, color #00d4ff)
- Row 3: Gold Price (line, filled, color #ffd700)
- Row 4: VIX (line, filled, color #ff4444)
- Row 5: USD Index (line, filled, color #a78bfa)

For each milestone in the event, add a vertical dashed line across ALL subplots using add_vline.

Make this chart height=900px — the visual centerpiece of the app.

**Winners & Losers + Recovery**

Two columns:
Left — horizontal bar chart: % change of all tracked assets from event start to peak impact
  - Sort descending
  - Green bars = positive, red bars = negative
  - Title: "Asset Performance During Event"

Right — Recovery timeline:
  - Horizontal bar chart: days for each asset to recover to pre-event level
  - Color by asset class
  - Title: "Days to Pre-Event Recovery"

**Milestones Table**

st.dataframe with styled table:
- Columns: Date | Milestone | Oil Δ% | S&P Δ% | Gold Δ% | Notes
- Compute the % changes automatically from the data for each milestone date
- Use st.dataframe with column_config for formatting

---

### pages/country_exposure.py — World Map

**Choropleth Map — Full Width**

Use px.choropleth:
- Data: World Bank fuel imports % of merchandise imports (or GDP)
- Projection: "natural earth"
- Color scale: "YlOrRd" (yellow to red — low to high exposure)
- Background ocean: #0a0a1a
- Hover tooltip: Country | Oil Import % | Estimated Shock Impact
- Add a "Shock Severity" slider (1.0x to 3.0x) that multiplies the impact score and re-renders the map

**Below Map: Two Columns**

Left — Top 15 Most Exposed Countries:
- Horizontal bar chart, sorted by exposure score
- Color by region (use a dict mapping country → region)
- Title: "Most Exposed Economies"

Right — Exposure vs. Wealth Scatter:
- x-axis: Oil import dependency %
- y-axis: GDP per capita (USD)
- Bubble size: Total GDP
- Color: region
- Add country name labels for top 10 most exposed
- Title: "Oil Dependency vs. Economic Development"

**Data Table**

st.dataframe with all countries, columns:
Country | Region | Oil Import % | GDP per Capita | Total GDP | Exposure Score
Add st.download_button to export as CSV.

---

### pages/markets.py — Markets Deep Dive

**Asset Selector**

st.multiselect letting user pick from all tracked assets (default: brent_oil, gold, sp500, vix, energy_etf)

**Normalized Price Chart — Full Width**

- All selected assets rebased to 100 at event start date
- Multi-line chart, one color per asset
- Add event milestone vertical lines
- Title: "Normalized Asset Performance (Event Start = 100)"

**Three Columns**

Left — Rolling Volatility:
- 30-day rolling standard deviation for each selected asset
- Multi-line chart
- Title: "30-Day Rolling Volatility"

Center — Drawdown Chart:
- Max drawdown from event start for each asset
- Area chart, red fill
- Title: "Drawdown from Event Start"

Right — Volume (equity ETFs only):
- Bar chart of daily volume for XLE and EEM
- Title: "Trading Volume — Energy & EM ETFs"

**Correlation Scatter Matrix**

px.scatter_matrix (SPLOM) for all selected assets during event period.
Color points by month to show temporal evolution.
Title: "Pairwise Asset Correlation Matrix"

---

## CACHING

Use `@st.cache_data(ttl=3600)` on ALL data-fetching functions.
Use `@st.cache_resource` for the FRED client object.
Show `st.spinner("Fetching market data...")` during all loads.

---

## ERROR HANDLING RULES

1. Every API call wrapped in try/except
2. On failure: `st.warning("⚠️ Live data unavailable — showing simulated data")` then use synthetic fallback
3. Never let the app crash — every page must always render something
4. Log errors to console only, never show stack traces to user

---

## SHARED UTILITIES (utils/helpers.py)

```python
def pct_change_from_start(series: pd.Series) -> float:
    """Returns % change from first non-null value."""
    ...

def rebase_to_100(df: pd.DataFrame) -> pd.DataFrame:
    """Rebase all columns to 100 at first row."""
    ...

def add_event_markers(fig, milestones: list, color="#ff4444"):
    """Add vertical dashed lines + annotations to a plotly figure."""
    for date, label in milestones:
        fig.add_vline(x=date, line_dash="dash", line_color=color, opacity=0.6)
        fig.add_annotation(x=date, text=label, showarrow=False, ...)
    return fig

def format_delta(value: float) -> str:
    """Returns formatted string like '+12.3%' or '-5.1%' with color."""
    ...
```

---

## FOOTER (all pages)

```python
st.markdown("""
<div class='footer'>
    Data: FRED (Federal Reserve Bank of St. Louis) · Yahoo Finance · World Bank · 
    Caldara & Iacoviello (2022) Geopolitical Risk Index · NewsAPI<br>
    Built for academic purposes · GeoRisk Terminal v1.0
</div>
""", unsafe_allow_html=True)
```

---

## BUILD ORDER (follow strictly)

1. `requirements.txt` + `.streamlit/config.toml`
2. `utils/styling.py` (CSS + plotly theme + colors)
3. `utils/helpers.py` (utility functions)
4. `data/gpr_data.py` (GPR loader + synthetic fallback)
5. `data/fetch_fred.py` (FRED fetcher + synthetic fallback)
6. `data/fetch_markets.py` (yfinance fetcher + synthetic fallback)
7. `data/fetch_worldbank.py` (World Bank fetcher + synthetic fallback)
8. `app.py` (entry point, sidebar, navigation — NO charts yet, just test navigation works)
9. `pages/dashboard.py` — build section by section
10. `pages/event_explorer.py`
11. `pages/country_exposure.py`
12. `pages/markets.py`

After each file: run the app and confirm it works before continuing.

---

*End of prompt. Follow the build order. Do not skip phases.*