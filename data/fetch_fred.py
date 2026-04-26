import streamlit as st
import pandas as pd

FRED_SERIES = {
    "brent_oil":  "DCOILBRENTEU",
    "wti_oil":    "DCOILWTICO",
    # gold removed — GOLDAMGBD228NLBM and GOLDPMGBD228NLBM are retired FRED series.
    # Use yfinance GC=F for gold price instead.
    "usd_index":  "DTWEXBGS",
    "vix":        "VIXCLS",
    "us_cpi":     "CPIAUCSL",
    "eur_usd":    "DEXUSEU",
    "jpy_usd":    "DEXJPUS",
    "gbp_usd":    "DEXUSUK",
    "cny_usd":    "DEXCHUS",
    "fed_funds":  "DFF",
    "us_10yr":    "DGS10",
}


@st.cache_resource
def _get_fred_client():
    try:
        from fredapi import Fred
        api_key = st.secrets.get("FRED_API_KEY", "")
        if api_key:
            return Fred(api_key=api_key)
    except Exception:
        pass
    return None


def _get_fred_client_or_error():
    """Returns (client, error_message). Distinguishes missing key vs bad key."""
    try:
        from fredapi import Fred
    except ImportError:
        return None, "The `fredapi` package is not installed. Run: pip install fredapi"

    try:
        api_key = st.secrets.get("FRED_API_KEY", "")
    except Exception as e:
        return None, f"Could not read `.streamlit/secrets.toml`: {e}"

    if not api_key:
        return None, "FRED_API_KEY is missing from `.streamlit/secrets.toml`. Add: FRED_API_KEY = \"your_key\""

    return Fred(api_key=api_key), None


@st.cache_data(ttl=3600)
def get_fred_series(series_id: str, name: str, start: str, end: str) -> pd.Series | None:
    """Fetch a single FRED series. Returns None on any failure."""
    fred = _get_fred_client()
    if fred is None:
        return None
    try:
        s = fred.get_series(series_id, observation_start=start, observation_end=end)
        s.name = name
        s = s.dropna()
        if len(s) > 0:
            return s
    except Exception as e:
        print(f"FRED fetch failed for {series_id}: {e}")
    return None


@st.cache_data(ttl=3600)
def get_fred_series_strict(series_id: str, name: str, start: str, end: str):
    """
    Fetch a single FRED series. Returns (series, error_message).
    Never falls back to synthetic data — returns (None, error) on any failure.
    Distinguishes missing key / bad key / no data / network errors.
    """
    fred, setup_err = _get_fred_client_or_error()
    if setup_err:
        return None, setup_err
    try:
        s = fred.get_series(series_id, observation_start=start, observation_end=end)
        s.name = name
        s = s.dropna()
        if len(s) == 0:
            return None, f"FRED returned no data for '{series_id}' in the selected date range."
        return s, None
    except Exception as e:
        err = str(e).lower()
        if "400" in err or "api_key" in err or "invalid" in err or "unauthorized" in err or "403" in err:
            return None, "FRED rejected the API key (invalid or expired). Check your FRED_API_KEY in `.streamlit/secrets.toml`."
        return None, f"FRED request failed for '{series_id}': {e}"


@st.cache_data(ttl=3600)
def get_all_fred_data(start: str, end: str) -> dict:
    """
    Fetch all FRED series for the given date range.
    Returns a dict of {name: pd.Series | None}. No synthetic fallback.
    """
    result = {}
    fred = _get_fred_client()
    for name, series_id in FRED_SERIES.items():
        if fred is not None:
            try:
                s = fred.get_series(series_id, observation_start=start, observation_end=end)
                s.name = name
                s = s.dropna()
                if len(s) > 0:
                    result[name] = s
                    continue
            except Exception as e:
                print(f"FRED fetch failed for {name} ({series_id}): {e}")
        result[name] = None
    return result
