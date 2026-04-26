import os
import pandas as pd
import streamlit as st

GPR_URL = "https://www.matteoiacoviello.com/gpr_files/data_gpr_export.xls"
CACHE_PATH = os.path.join(os.path.dirname(__file__), "gpr_cache.xls")


@st.cache_data(ttl=3600)
def get_gpr_data():
    """
    Load the Caldara-Iacoviello GPR index.
    Downloads from the official URL and caches locally.
    Returns None if unavailable — no synthetic fallback.
    """
    # Try local cache first
    if os.path.exists(CACHE_PATH):
        try:
            df = pd.read_excel(CACHE_PATH, sheet_name=0)
            df = _parse_gpr_df(df)
            if df is not None and len(df) > 0:
                return df
        except Exception:
            pass

    # Try downloading from URL
    try:
        df = pd.read_excel(GPR_URL, sheet_name=0)
        df = _parse_gpr_df(df)
        if df is not None and len(df) > 0:
            try:
                import requests
                r = requests.get(GPR_URL, timeout=15)
                with open(CACHE_PATH, "wb") as f:
                    f.write(r.content)
            except Exception:
                pass
            return df
    except Exception as e:
        print(f"GPR download failed: {e}")

    return None


def _parse_gpr_df(df):
    """Parse raw GPR Excel DataFrame into clean indexed DataFrame."""
    try:
        date_col = None
        for col in df.columns:
            if str(col).lower() in ("date", "month", "year"):
                date_col = col
                break
        if date_col is None:
            date_col = df.columns[0]

        df[date_col] = pd.to_datetime(df[date_col], errors="coerce")
        df = df.dropna(subset=[date_col])
        df = df.set_index(date_col)
        df.index.name = "date"
        df = df.sort_index()

        gpr_cols = [c for c in df.columns if str(c).upper().startswith("GPR")]
        if not gpr_cols:
            gpr_cols = list(df.columns[:4])
        df = df[gpr_cols].apply(pd.to_numeric, errors="coerce")
        return df
    except Exception as e:
        print(f"GPR parse error: {e}")
        return None
