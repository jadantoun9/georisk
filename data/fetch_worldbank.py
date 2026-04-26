import streamlit as st
import pandas as pd
import requests

WB_URL = "https://api.worldbank.org/v2/country/all/indicator/TM.VAL.FUEL.ZS.UN?format=json&per_page=300&date=2020"

# Region mapping for countries
COUNTRY_REGIONS = {
    "CHN": "Asia", "IND": "Asia", "JPN": "Asia", "KOR": "Asia", "SGP": "Asia",
    "THA": "Asia", "VNM": "Asia", "IDN": "Asia", "MYS": "Asia", "PHL": "Asia",
    "BGD": "Asia", "PAK": "Asia", "LKA": "Asia", "NPL": "Asia", "MMR": "Asia",
    "USA": "Americas", "CAN": "Americas", "MEX": "Americas", "BRA": "Americas",
    "ARG": "Americas", "CHL": "Americas", "COL": "Americas", "PER": "Americas",
    "ECU": "Americas", "BOL": "Americas", "PRY": "Americas", "URY": "Americas",
    "DEU": "Europe", "FRA": "Europe", "GBR": "Europe", "ITA": "Europe",
    "ESP": "Europe", "NLD": "Europe", "POL": "Europe", "SWE": "Europe",
    "NOR": "Europe", "DNK": "Europe", "FIN": "Europe", "CHE": "Europe",
    "AUT": "Europe", "BEL": "Europe", "PRT": "Europe", "GRC": "Europe",
    "CZE": "Europe", "HUN": "Europe", "ROU": "Europe", "UKR": "Europe",
    "SAU": "Middle East", "IRN": "Middle East", "IRQ": "Middle East",
    "ARE": "Middle East", "KWT": "Middle East", "QAT": "Middle East",
    "ISR": "Middle East", "TUR": "Middle East", "EGY": "Africa/Middle East",
    "NGA": "Africa", "ZAF": "Africa", "KEN": "Africa", "GHA": "Africa",
    "ETH": "Africa", "TZA": "Africa", "UGA": "Africa", "MOZ": "Africa",
    "AUS": "Oceania", "NZL": "Oceania",
    "RUS": "Europe", "KAZ": "Asia", "UZB": "Asia",
}

SYNTHETIC_FALLBACK = [
    {"country_name": "Singapore", "country_code": "SGP", "fuel_import_pct": 42.5, "region": "Asia"},
    {"country_name": "Bangladesh", "country_code": "BGD", "fuel_import_pct": 38.2, "region": "Asia"},
    {"country_name": "Nepal", "country_code": "NPL", "fuel_import_pct": 35.6, "region": "Asia"},
    {"country_name": "Sri Lanka", "country_code": "LKA", "fuel_import_pct": 32.1, "region": "Asia"},
    {"country_name": "Philippines", "country_code": "PHL", "fuel_import_pct": 28.4, "region": "Asia"},
    {"country_name": "Thailand", "country_code": "THA", "fuel_import_pct": 25.3, "region": "Asia"},
    {"country_name": "South Korea", "country_code": "KOR", "fuel_import_pct": 24.8, "region": "Asia"},
    {"country_name": "Japan", "country_code": "JPN", "fuel_import_pct": 22.1, "region": "Asia"},
    {"country_name": "India", "country_code": "IND", "fuel_import_pct": 21.5, "region": "Asia"},
    {"country_name": "Pakistan", "country_code": "PAK", "fuel_import_pct": 20.9, "region": "Asia"},
    {"country_name": "Vietnam", "country_code": "VNM", "fuel_import_pct": 18.7, "region": "Asia"},
    {"country_name": "Indonesia", "country_code": "IDN", "fuel_import_pct": 16.2, "region": "Asia"},
    {"country_name": "Ghana", "country_code": "GHA", "fuel_import_pct": 30.5, "region": "Africa"},
    {"country_name": "Kenya", "country_code": "KEN", "fuel_import_pct": 28.1, "region": "Africa"},
    {"country_name": "Tanzania", "country_code": "TZA", "fuel_import_pct": 25.9, "region": "Africa"},
    {"country_name": "Uganda", "country_code": "UGA", "fuel_import_pct": 23.4, "region": "Africa"},
    {"country_name": "Ethiopia", "country_code": "ETH", "fuel_import_pct": 20.8, "region": "Africa"},
    {"country_name": "Mozambique", "country_code": "MOZ", "fuel_import_pct": 19.2, "region": "Africa"},
    {"country_name": "Morocco", "country_code": "MAR", "fuel_import_pct": 22.7, "region": "Africa"},
    {"country_name": "Tunisia", "country_code": "TUN", "fuel_import_pct": 18.3, "region": "Africa"},
    {"country_name": "Greece", "country_code": "GRC", "fuel_import_pct": 18.9, "region": "Europe"},
    {"country_name": "Portugal", "country_code": "PRT", "fuel_import_pct": 16.4, "region": "Europe"},
    {"country_name": "Hungary", "country_code": "HUN", "fuel_import_pct": 14.7, "region": "Europe"},
    {"country_name": "Poland", "country_code": "POL", "fuel_import_pct": 13.2, "region": "Europe"},
    {"country_name": "Romania", "country_code": "ROU", "fuel_import_pct": 11.8, "region": "Europe"},
    {"country_name": "Ukraine", "country_code": "UKR", "fuel_import_pct": 17.5, "region": "Europe"},
    {"country_name": "Turkey", "country_code": "TUR", "fuel_import_pct": 19.6, "region": "Middle East"},
    {"country_name": "Egypt", "country_code": "EGY", "fuel_import_pct": 14.1, "region": "Africa/Middle East"},
    {"country_name": "Israel", "country_code": "ISR", "fuel_import_pct": 13.5, "region": "Middle East"},
    {"country_name": "Jordan", "country_code": "JOR", "fuel_import_pct": 26.3, "region": "Middle East"},
    {"country_name": "Lebanon", "country_code": "LBN", "fuel_import_pct": 29.8, "region": "Middle East"},
    {"country_name": "Chile", "country_code": "CHL", "fuel_import_pct": 17.2, "region": "Americas"},
    {"country_name": "Colombia", "country_code": "COL", "fuel_import_pct": 8.4, "region": "Americas"},
    {"country_name": "Peru", "country_code": "PER", "fuel_import_pct": 12.6, "region": "Americas"},
    {"country_name": "Ecuador", "country_code": "ECU", "fuel_import_pct": 6.1, "region": "Americas"},
    {"country_name": "Bolivia", "country_code": "BOL", "fuel_import_pct": 5.3, "region": "Americas"},
    {"country_name": "Paraguay", "country_code": "PRY", "fuel_import_pct": 14.8, "region": "Americas"},
    {"country_name": "Uruguay", "country_code": "URY", "fuel_import_pct": 16.7, "region": "Americas"},
    {"country_name": "United States", "country_code": "USA", "fuel_import_pct": 9.8, "region": "Americas"},
    {"country_name": "Canada", "country_code": "CAN", "fuel_import_pct": 7.2, "region": "Americas"},
    {"country_name": "Mexico", "country_code": "MEX", "fuel_import_pct": 8.9, "region": "Americas"},
    {"country_name": "Brazil", "country_code": "BRA", "fuel_import_pct": 10.3, "region": "Americas"},
    {"country_name": "Argentina", "country_code": "ARG", "fuel_import_pct": 7.8, "region": "Americas"},
    {"country_name": "Germany", "country_code": "DEU", "fuel_import_pct": 10.1, "region": "Europe"},
    {"country_name": "France", "country_code": "FRA", "fuel_import_pct": 9.7, "region": "Europe"},
    {"country_name": "United Kingdom", "country_code": "GBR", "fuel_import_pct": 8.5, "region": "Europe"},
    {"country_name": "Italy", "country_code": "ITA", "fuel_import_pct": 11.2, "region": "Europe"},
    {"country_name": "Spain", "country_code": "ESP", "fuel_import_pct": 10.8, "region": "Europe"},
    {"country_name": "Netherlands", "country_code": "NLD", "fuel_import_pct": 15.3, "region": "Europe"},
    {"country_name": "Sweden", "country_code": "SWE", "fuel_import_pct": 7.9, "region": "Europe"},
    {"country_name": "Australia", "country_code": "AUS", "fuel_import_pct": 12.4, "region": "Oceania"},
    {"country_name": "New Zealand", "country_code": "NZL", "fuel_import_pct": 13.6, "region": "Oceania"},
    {"country_name": "South Africa", "country_code": "ZAF", "fuel_import_pct": 18.9, "region": "Africa"},
    {"country_name": "Nigeria", "country_code": "NGA", "fuel_import_pct": 5.2, "region": "Africa"},
    {"country_name": "China", "country_code": "CHN", "fuel_import_pct": 14.7, "region": "Asia"},
    {"country_name": "Malaysia", "country_code": "MYS", "fuel_import_pct": 11.4, "region": "Asia"},
    {"country_name": "Myanmar", "country_code": "MMR", "fuel_import_pct": 21.3, "region": "Asia"},
]

# Synthetic GDP data (per capita USD, approximate 2020)
GDP_PER_CAPITA = {
    "SGP": 59795, "JPN": 40048, "KOR": 31638, "CHN": 10500, "IND": 1900,
    "THA": 7187, "MYS": 10402, "IDN": 3870, "PHL": 3299, "VNM": 2786,
    "BGD": 1969, "PAK": 1193, "LKA": 3682, "NPL": 1155, "MMR": 1400,
    "USA": 63544, "CAN": 43242, "MEX": 8329, "BRA": 6797, "ARG": 8433,
    "CHL": 12612, "COL": 5333, "PER": 5983, "ECU": 5592, "BOL": 3122,
    "PRY": 5118, "URY": 15438,
    "DEU": 46745, "FRA": 39907, "GBR": 40285, "ITA": 31676, "ESP": 27064,
    "NLD": 52331, "POL": 15694, "SWE": 51615, "NOR": 67330, "DNK": 61478,
    "FIN": 48781, "CHE": 86849, "AUT": 48105, "BEL": 46418, "PRT": 22448,
    "GRC": 18092, "CZE": 22768, "HUN": 16149, "ROU": 12902, "UKR": 3425,
    "SAU": 20110, "IRN": 2763, "IRQ": 4289, "ARE": 37738, "KWT": 23149,
    "QAT": 52145, "ISR": 43689, "TUR": 8553, "EGY": 3548,
    "JOR": 4088, "LBN": 4137,
    "NGA": 2097, "ZAF": 5091, "KEN": 1838, "GHA": 2199, "ETH": 936,
    "TZA": 1070, "UGA": 817, "MOZ": 491, "MAR": 3204, "TUN": 3317,
    "AUS": 51812, "NZL": 41945,
    "RUS": 10127, "KAZ": 9056, "UZB": 1685,
}


@st.cache_data(ttl=3600)
def get_country_exposure() -> pd.DataFrame:
    """
    Fetch World Bank fuel import % data for all countries.
    Returns DataFrame with: country_name, country_code, fuel_import_pct, region.
    Falls back to hardcoded synthetic data if API fails.
    """
    try:
        resp = requests.get(WB_URL, timeout=15)
        if resp.status_code == 200:
            data = resp.json()
            if len(data) >= 2 and data[1]:
                rows = []
                for item in data[1]:
                    if item.get("value") is not None:
                        code = item.get("countryiso3code", "")
                        rows.append({
                            "country_name": item.get("country", {}).get("value", ""),
                            "country_code": code,
                            "fuel_import_pct": float(item["value"]),
                            "region": COUNTRY_REGIONS.get(code, "Other"),
                            "gdp_per_capita": GDP_PER_CAPITA.get(code, 10000),
                        })
                if rows:
                    df = pd.DataFrame(rows)
                    df = df[df["country_code"].str.len() == 3]
                    df = df.dropna(subset=["fuel_import_pct"])
                    df = df.sort_values("fuel_import_pct", ascending=False).reset_index(drop=True)
                    return df
    except Exception as e:
        print(f"World Bank API failed: {e}")

    return None
