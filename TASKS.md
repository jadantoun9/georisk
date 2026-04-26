# GeoRisk Terminal — Agentic Build Tasks

## Instructions for Claude Code
Read the full project spec in `georisk_terminal_prompt.md` before starting.
Work through each task below in order.
After completing each task, mark it as done by changing `[ ]` to `[x]`.
After every task, run the app with `streamlit run app.py --server.headless true` and confirm no errors before moving to the next task.
Never skip a task. Never work on two tasks simultaneously.
If a task fails after 3 attempts, write a `ERRORS.md` file describing what failed and move to the next task.

---

## PHASE 1 — Project Foundation

- [x] **Task 1** — Create the full folder structure: `pages/`, `data/`, `utils/`, `assets/`, `.streamlit/`. Create empty `__init__.py` in each Python package folder.

- [x] **Task 2** — Write `requirements.txt` with all dependencies as specified in the prompt.

- [x] **Task 3** — Write `.streamlit/config.toml` with the dark theme settings.

- [x] **Task 4** — Write `utils/styling.py` with: `inject_css()` function containing all CSS, `PLOTLY_DARK` dict, and `COLORS` dict.

- [x] **Task 5** — Write `utils/helpers.py` with: `pct_change_from_start()`, `rebase_to_100()`, `add_event_markers()`, `format_delta()`, and `synthetic_series()` functions.

- [x] **Task 6** — Write `app.py` with: page config, sidebar with event selector (all preset events), navigation using streamlit-option-menu, and routing to page files. No charts yet — just navigation. Confirm `streamlit run app.py` runs without errors.

---

## PHASE 2 — Data Layer

- [x] **Task 7** — Write `data/gpr_data.py`: function to download and cache the Caldara-Iacoviello GPR index Excel file from `https://www.matteoiacoviello.com/gpr_files/data_gpr_export.xls`. Parse into a DataFrame with a proper datetime index. Include a synthetic fallback that generates a realistic GPR-like series from 1985 to today using numpy.

- [x] **Task 8** — Write `data/fetch_fred.py`: function `get_fred_series(series_id, start, end)` using the fredapi library and `st.secrets.get("FRED_API_KEY", "")`. Fetch all series defined in FRED_SERIES dict. Include synthetic fallback for every series using `synthetic_series()` from helpers. Wrap everything in try/except.

- [x] **Task 9** — Write `data/fetch_markets.py`: function `get_yfinance_data(ticker, start, end)` using yfinance. Fetch all tickers in YFINANCE_TICKERS dict. Return adjusted close prices as a DataFrame. Include synthetic fallbacks.

- [x] **Task 10** — Write `data/fetch_worldbank.py`: function `get_country_exposure()` that calls the World Bank API for indicator `TM.VAL.FUEL.ZS.UN` (fuel imports % of merchandise imports) for all countries, year 2020. Parse into a clean DataFrame with columns: country_name, country_code, fuel_import_pct. Include a hardcoded synthetic fallback with at least 50 countries if the API fails.

---

## PHASE 3 — Dashboard Page

- [x] **Task 11** — Write `pages/dashboard.py` — KPI section only: 5 custom HTML metric cards in a st.columns(5) layout showing Brent Oil, Gold, VIX, USD Index, BDI. Each card shows current value and % change since event start. Use the custom HTML metric card style from the CSS.

- [x] **Task 12** — Add to `pages/dashboard.py` — GPR Index chart: full-width plotly line chart of the GPR index from 1985 to today. Shade the selected event date range in semi-transparent red. Add vertical dashed lines with labels for each event milestone.

- [x] **Task 13** — Add to `pages/dashboard.py` — Oil chart (left) and Gold/VIX dual-axis chart (right) in a 2-column layout. Oil chart: dual lines Brent + WTI over event period. Gold/VIX chart: dual y-axis with gold on left and VIX on right.

- [x] **Task 14** — Add to `pages/dashboard.py` — 3-column row: Currency impact bar chart, BDI shipping chart, and CPI inflation comparison bar chart.

- [x] **Task 15** — Add to `pages/dashboard.py` — Full-width correlation heatmap using px.imshow. Compute Pearson correlation between all available series for the event period. Add footer.

---

## PHASE 4 — Event Explorer Page

- [x] **Task 16** — Write `pages/event_explorer.py` — Event summary card: styled HTML card with event name, date range, region, description, and colored tag badges.

- [x] **Task 17** — Add to `pages/event_explorer.py` — Cascade Timeline chart: plotly make_subplots with 5 rows (GPR, Brent Oil, Gold, VIX, USD Index), shared x-axis, height=900px. Add milestone vertical lines across all subplots using add_vline.

- [x] **Task 18** — Add to `pages/event_explorer.py` — Winners & Losers bar chart (left) and Recovery Timeline bar chart (right) in 2-column layout.

- [x] **Task 19** — Add to `pages/event_explorer.py` — Milestones table using st.dataframe with computed % changes for oil, S&P, and gold at each milestone date. Add footer.

---

## PHASE 5 — Country Exposure Page

- [x] **Task 20** — Write `pages/country_exposure.py` — Choropleth world map using px.choropleth with World Bank fuel import data. Dark ocean background. Shock Severity slider (1.0x–3.0x) that rescales the color values. Rich hover tooltip.

- [x] **Task 21** — Add to `pages/country_exposure.py` — Top 15 most exposed countries horizontal bar chart (left) and oil dependency vs GDP per capita bubble scatter plot (right).

- [x] **Task 22** — Add to `pages/country_exposure.py` — Full sortable data table with all countries and a CSV download button. Add footer.

---

## PHASE 6 — Markets Deep Dive Page

- [x] **Task 23** — Write `pages/markets.py` — Asset multiselect and normalized price chart (rebased to 100 at event start) with milestone markers.

- [x] **Task 24** — Add to `pages/markets.py` — 3-column layout: rolling 30-day volatility chart, drawdown chart, and volume bar chart for equity ETFs.

- [x] **Task 25** — Add to `pages/markets.py` — Correlation scatter matrix (px.scatter_matrix / SPLOM) for selected assets. Add footer.

---

## PHASE 7 — Polish & Hardening

- [x] **Task 26** — Go through every page and confirm the PLOTLY_DARK template is applied to every single chart. Fix any chart that doesn't match the dark theme.

- [x] **Task 27** — Add `st.spinner()` loading indicators to every data fetch call across all pages.

- [x] **Task 28** — Add a `st.download_button` for CSV export on every page (Dashboard, Event Explorer, Country Exposure, Markets).

- [x] **Task 29** — Test every page with "Custom Event" selected. Make sure custom date inputs work and all charts re-render correctly for any arbitrary date range.

- [x] **Task 30** — Final check: remove any hardcoded test values, confirm all pages render without errors both with and without API keys, write a clean `README.md` with setup instructions and how to get free API keys.

---

## Done Condition
All 30 tasks marked [x]. `streamlit run app.py` runs cleanly. All 4 pages render without errors. App works with and without API keys.
