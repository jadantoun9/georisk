import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go

from utils.styling import PLOTLY_DARK, COLORS, inject_css
from data.fetch_worldbank import get_country_exposure

# Approximate total GDP (billions USD, 2020) by country code
COUNTRY_GDP_TOTAL = {
    "USA": 20936, "CHN": 14723, "JPN": 5065, "DEU": 3806, "GBR": 2708,
    "FRA": 2716, "IND": 2623, "ITA": 1886, "CAN": 1644, "KOR": 1631,
    "RUS": 1483, "AUS": 1330, "BRA": 1444, "ESP": 1281, "MEX": 1076,
    "IDN": 1058, "NLD": 902, "SAU": 700, "TUR": 720, "CHE": 752,
    "POL": 596, "SWE": 540, "BEL": 524, "ARG": 383, "NOR": 362,
    "AUT": 433, "UAE": 358, "ARE": 358, "NGA": 432, "ZAF": 301,
    "DNK": 356, "SGP": 340, "MYS": 337, "PHL": 362, "COL": 271,
    "PRT": 228, "VNM": 271, "IRQ": 167, "IRN": 191, "BGD": 324,
    "CZE": 246, "HUN": 155, "ROU": 250, "GRC": 187, "EGY": 361,
    "CHL": 253, "FIN": 272, "ISR": 387, "PER": 203, "NZL": 213,
    "PAK": 263, "KWT": 106, "QAT": 145, "LKA": 80, "ETH": 96,
    "KEN": 101, "GHA": 67, "TZA": 63, "TUN": 39, "MAR": 112,
    "JOR": 43, "LBN": 19, "URY": 53, "PRY": 35, "BOL": 37,
    "ECU": 99, "MMR": 76, "NPL": 33, "UGA": 37, "MOZ": 14,
}

REGION_COLORS = {
    "Asia": "#00d4ff",
    "Americas": "#00ff88",
    "Europe": "#a78bfa",
    "Middle East": "#ff6b35",
    "Africa": "#ffd700",
    "Africa/Middle East": "#ff4488",
    "Oceania": "#ffffff",
    "Other": "#888888",
}


def render(event):
    inject_css()

    # ── Data Loading ──────────────────────────────────────────────────────────
    with st.spinner("Loading country exposure data..."):
        df = get_country_exposure()

    if df is None:
        st.error("World Bank API unavailable. Country exposure data could not be loaded.")
        return

    # Add total GDP
    df["gdp_total_bn"] = df["country_code"].map(COUNTRY_GDP_TOTAL).fillna(50)

    # Shock Severity Slider
    st.markdown("<div class='section-header'>Global Fuel Import Exposure</div>", unsafe_allow_html=True)
    shock = st.slider(
        "Shock Severity Multiplier",
        min_value=1.0, max_value=3.0, value=1.0, step=0.1,
        help="Multiply fuel import exposure by this factor to model an oil price shock",
    )

    df["exposure_score"] = (df["fuel_import_pct"] * shock).round(2)

    # ── Section 1: Choropleth Map ──────────────────────────────────────────────
    fig_map = px.choropleth(
        df,
        locations="country_code",
        color="exposure_score",
        hover_name="country_name",
        hover_data={
            "country_code": False,
            "fuel_import_pct": ":.1f",
            "exposure_score": ":.1f",
            "region": True,
        },
        color_continuous_scale="YlOrRd",
        labels={
            "exposure_score": f"Exposure Score ({shock}x)",
            "fuel_import_pct": "Fuel Import %",
        },
        projection="natural earth",
        title=f"Global Oil Import Exposure (Shock Severity: {shock}x)",
    )
    fig_map.update_layout(
        **PLOTLY_DARK,
        height=520,
        geo=dict(
            bgcolor="#0a0a1a",
            showland=True, landcolor="#1a1a2e",
            showocean=True, oceancolor="#0a0a1a",
            showlakes=True, lakecolor="#0a0a1a",
            showframe=False,
            showcountries=True, countrycolor="#2a2a4a",
            showcoastlines=True, coastlinecolor="#2a2a4a",
        ),
        coloraxis_colorbar=dict(
            title=f"Score ({shock}x)",
            tickfont=dict(color="#e0e0e0"),
            titlefont=dict(color="#e0e0e0"),
        ),
    )
    st.plotly_chart(fig_map, use_container_width=True)

    # ── Section 2: Top 15 + Scatter ───────────────────────────────────────────
    st.markdown("<div class='section-header'>Most Exposed Economies</div>", unsafe_allow_html=True)

    col_bar, col_scatter = st.columns(2)

    with col_bar:
        top15 = df.nlargest(15, "exposure_score").copy()
        top15["region"] = top15["country_code"].map(
            lambda c: df.loc[df["country_code"] == c, "region"].values[0] if len(df.loc[df["country_code"] == c]) > 0 else "Other"
        )
        top15["color"] = top15["region"].map(REGION_COLORS).fillna("#888")

        fig_bar = go.Figure(go.Bar(
            y=top15["country_name"],
            x=top15["exposure_score"],
            orientation="h",
            marker_color=top15["color"],
            text=top15["exposure_score"].apply(lambda x: f"{x:.1f}%"),
            textposition="outside",
            customdata=top15[["region", "fuel_import_pct"]].values,
            hovertemplate="<b>%{y}</b><br>Region: %{customdata[0]}<br>Fuel Import: %{customdata[1]:.1f}%<br>Score: %{x:.1f}%<extra></extra>",
        ))
        fig_bar.update_layout(
            **PLOTLY_DARK,
            title="Top 15 Most Exposed Economies",
            xaxis_title="Exposure Score (%)",
            height=420,
        )
        fig_bar.update_yaxes(autorange="reversed")
        st.plotly_chart(fig_bar, use_container_width=True)

    with col_scatter:
        scatter_df = df.dropna(subset=["gdp_per_capita", "fuel_import_pct"]).copy()
        scatter_df["gdp_total_bn"] = scatter_df["country_code"].map(COUNTRY_GDP_TOTAL).fillna(50)
        scatter_df["bubble_size"] = np.sqrt(scatter_df["gdp_total_bn"]).clip(3, 50)

        # Label top 10 most exposed
        top10_codes = scatter_df.nlargest(10, "exposure_score")["country_code"].tolist()
        scatter_df["label"] = scatter_df.apply(
            lambda row: row["country_name"] if row["country_code"] in top10_codes else "", axis=1
        )

        fig_scatter = px.scatter(
            scatter_df,
            x="fuel_import_pct",
            y="gdp_per_capita",
            size="bubble_size",
            color="region",
            text="label",
            hover_name="country_name",
            hover_data={"fuel_import_pct": ":.1f", "gdp_per_capita": ":,.0f", "bubble_size": False, "label": False},
            color_discrete_map=REGION_COLORS,
            labels={"fuel_import_pct": "Fuel Import %", "gdp_per_capita": "GDP per Capita (USD)"},
            title="Oil Dependency vs. Economic Development",
        )
        fig_scatter.update_traces(textposition="top center", textfont_size=8)
        fig_scatter.update_layout(
            **PLOTLY_DARK,
            height=420,
        )
        st.plotly_chart(fig_scatter, use_container_width=True)

    # ── Section 3: Data Table ──────────────────────────────────────────────────
    st.markdown("<div class='section-header'>Country Data Table</div>", unsafe_allow_html=True)

    table_df = df[["country_name", "region", "fuel_import_pct", "gdp_per_capita", "gdp_total_bn", "exposure_score"]].copy()
    table_df.columns = ["Country", "Region", "Oil Import %", "GDP per Capita", "Total GDP (bn)", "Exposure Score"]
    table_df = table_df.sort_values("Exposure Score", ascending=False).reset_index(drop=True)

    st.dataframe(
        table_df,
        use_container_width=True,
        column_config={
            "Country": st.column_config.TextColumn("Country"),
            "Region": st.column_config.TextColumn("Region"),
            "Oil Import %": st.column_config.NumberColumn("Oil Import %", format="%.1f%%"),
            "GDP per Capita": st.column_config.NumberColumn("GDP per Capita", format="$%,.0f"),
            "Total GDP (bn)": st.column_config.NumberColumn("Total GDP (bn USD)", format="$%,.0f"),
            "Exposure Score": st.column_config.NumberColumn("Exposure Score", format="%.1f%%"),
        },
        hide_index=True,
    )

    st.download_button(
        "⬇ Download Country Data (CSV)",
        data=table_df.to_csv(index=False),
        file_name="country_exposure.csv",
        mime="text/csv",
        key="dl_country",
    )

    # Footer
    st.markdown("""
    <div class='footer'>
        Data: World Bank (TM.VAL.FUEL.ZS.UN indicator, 2020) · IMF GDP estimates<br>
        Built for academic purposes · GeoRisk Terminal v1.0
    </div>
    """, unsafe_allow_html=True)
