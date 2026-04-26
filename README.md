# GeoRisk Terminal

A Streamlit-based Geopolitical Risk & Global Economic Impact Dashboard.

Select any geopolitical event (preset or custom) and explore its economic ripple effects across global markets — oil, gold, shipping, currencies, equities, and inflation — all overlaid on a geopolitical risk timeline.

---

## Setup

### 1. Install dependencies

```bash
pip install -r requirements.txt
```

### 2. Configure API keys (optional but recommended)

Copy the secrets template and add your keys:

```bash
cp secret.toml .streamlit/secrets.toml
```

Edit `.streamlit/secrets.toml`:

```toml
FRED_API_KEY = "your_fred_key_here"
```

**Free FRED key:** https://fred.stlouisfed.org/docs/api/api_key.html  
(Register → My Account → API Keys → Request API Key)

> **Note:** The app works fully without API keys using realistic synthetic data.

### 3. Run the app

```bash
streamlit run app.py
```

Open http://localhost:8501 in your browser.

---

## Features

| Page | Description |
|------|-------------|
| **Dashboard** | KPI cards, GPR index, oil/gold/VIX charts, currency impact, correlation heatmap |
| **Event Explorer** | Event summary, cascade timeline (5 subplots), winners/losers, milestone table |
| **Country Exposure** | Choropleth world map, shock severity slider, top-15 bar chart, scatter plot |
| **Markets Deep Dive** | Asset selector, normalized prices, rolling volatility, drawdown, SPLOM |

### Preset Events
- Russia-Ukraine War (2022)
- Strait of Hormuz Tensions (2019)
- COVID-19 Pandemic (2020)
- Gulf War (1990)
- 9/11 Attacks (2001)
- Iran Nuclear Deal Collapse (2018)
- **Custom Event** — pick any date range

---

## Data Sources

- **FRED** (Federal Reserve Bank of St. Louis) — oil, gold, VIX, USD index, CPI, currencies
- **Yahoo Finance** — equity ETFs (XLE, GLD, EEM, ITA, VGK), S&P 500
- **World Bank API** — fuel import % of merchandise imports by country
- **Caldara & Iacoviello (2022)** — Geopolitical Risk Index (GPR)

All data fetches include synthetic fallbacks using Geometric Brownian Motion — the app always renders something even without internet or API keys.

---

## Project Structure

```
├── app.py                   # Entry point, sidebar, navigation
├── pages/
│   ├── dashboard.py         # Overview dashboard
│   ├── event_explorer.py    # Event deep dive
│   ├── country_exposure.py  # World map & country data
│   └── markets.py           # Markets deep dive
├── data/
│   ├── gpr_data.py          # GPR index loader
│   ├── fetch_fred.py        # FRED API fetcher
│   ├── fetch_markets.py     # yfinance fetcher
│   └── fetch_worldbank.py   # World Bank API fetcher
├── utils/
│   ├── styling.py           # CSS, Plotly dark theme, color palette
│   └── helpers.py           # Utility functions
├── .streamlit/
│   ├── config.toml          # Dark theme configuration
│   └── secrets.toml         # API keys (create manually, never commit)
└── requirements.txt
```

---

*GeoRisk Terminal v1.0 — Built for academic purposes*
# georisk
