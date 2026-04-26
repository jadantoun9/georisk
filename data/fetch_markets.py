import streamlit as st
import pandas as pd

YFINANCE_TICKERS = {
    "sp500":       "^GSPC",
    "energy_etf":  "XLE",
    "gold_etf":    "GLD",
    "oil_etf":     "USO",
    "em_etf":      "EEM",
    "nat_gas":     "NG=F",
    "vix_etf":     "^VIX",
    "europe_etf":  "VGK",
    "defense_etf": "ITA",
}


@st.cache_data(ttl=3600)
def get_yfinance_data(ticker: str, name: str, start: str, end: str) -> pd.Series | None:
    """Fetch adjusted close prices for a single ticker. Returns None on failure."""
    try:
        import yfinance as yf
        df = yf.download(ticker, start=start, end=end, auto_adjust=True, progress=False)
        if df is not None and len(df) > 5:
            s = df["Close"].squeeze()
            s.name = name
            s = s.dropna()
            return s
    except Exception as e:
        print(f"yfinance fetch failed for {ticker}: {e}")
    return None


@st.cache_data(ttl=3600)
def get_yfinance_volume(ticker: str, name: str, start: str, end: str) -> pd.Series | None:
    """Fetch volume for a ticker. Returns None on failure."""
    try:
        import yfinance as yf
        df = yf.download(ticker, start=start, end=end, auto_adjust=True, progress=False)
        if df is not None and len(df) > 5 and "Volume" in df.columns:
            s = df["Volume"].squeeze()
            s.name = name
            return s.dropna()
    except Exception as e:
        print(f"yfinance volume fetch failed for {ticker}: {e}")
    return None


@st.cache_data(ttl=3600)
def get_all_market_data(start: str, end: str) -> dict:
    """
    Fetch all yfinance tickers for the given date range.
    Returns dict of {name: pd.Series | None}. No synthetic fallback.
    """
    result = {}
    for name, ticker in YFINANCE_TICKERS.items():
        result[name] = get_yfinance_data(ticker, name, start, end)
    return result
