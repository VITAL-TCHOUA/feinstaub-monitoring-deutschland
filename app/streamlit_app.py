import sys
from pathlib import Path
sys.path.append(str(Path(__file__).resolve().parent.parent))

import streamlit as st
import pandas as pd
import folium
from streamlit_folium import st_folium
import plotly.express as px
from src.cities import CITIES
from src.data_fetcher import fetch_combined, save_to_database
from src.iqair import get_city_data, parse_iqair_data 
from src.alerts import get_pm25_level, get_pm10_level, create_alert_message


st.set_page_config(
    page_title="Feinstaub-Monitoring Deutschland",
    page_icon="🌫️",
    layout="wide"
)

st.title("🌫️ Feinstaub-Monitoring Deutschland")
st.markdown("Interaktive Visualisierung von Feinstaub- und Wetterdaten für deutsche Großstädte")

# Sidebar
st.sidebar.header("Einstellungen")

city = st.sidebar.selectbox(
    "Stadt auswählen",
    options=sorted(CITIES.keys()),
    index=sorted(CITIES.keys()).index("Stuttgart")
)

pollutant = st.sidebar.radio(
    "Schadstoff anzeigen",
    options=["PM2.5", "PM10"],
    index=0
)

if st.sidebar.button("Daten aktualisieren", type="primary"):
    with st.spinner(f"Lade Daten für {city}..."):
        df = fetch_combined(city)
        save_to_database(df)
        st.session_state["last_df"] = df

        iqair_raw = get_city_data(city)
        iqair = parse_iqair_data(iqair_raw, city) if iqair_raw else {}
        st.session_state["iqair"] = iqair

        st.success(f"{len(df)} Sensoren geladen. {df['temperature'].notna().sum()} mit Wetterdaten verknüpft.")

df = st.session_state.get("last_df", pd.DataFrame())
iqair = st.session_state.get("iqair", {})

# ========== Karte + Kennzahlen ==========
col1, col2 = st.columns([2, 1])

with col1:
    st.subheader(f"Karte – {city}")
    center = CITIES[city]["center"]
    m = folium.Map(location=center, zoom_start=12, tiles="OpenStreetMap")

    if not df.empty:
        for _, row in df.iterrows():
            value = row["pm25"] if pollutant == "PM2.5" else row["pm10"]
            if pd.isna(value):
                continue

            color = "green" if value <= 10 else "orange" if value <= 20 else "red"

            popup_text = f"""
            <b>Sensor {row['sensor_id']}</b><br>
            PM2.5: {row['pm25']}<br>
            PM10: {row['pm10']}<br>
            Temp: {row.get('temperature', '–')} °C<br>
            Feuchte: {row.get('humidity', '–')} %
            """
            folium.CircleMarker(
                location=[row["lat"], row["lon"]],
                radius=7,
                color=color,
                fill=True,
                fill_color=color,
                fill_opacity=0.7,
                popup=folium.Popup(popup_text, max_width=250)
            ).add_to(m)

    st_folium(m, width=800, height=480)

with col2:
    st.subheader("Sensor.Community")
    if not df.empty:
        st.metric("Sensoren aktiv", len(df))
        st.metric("Mit Wetterdaten", int(df["temperature"].notna().sum()))
        st.metric("Ø PM2.5", f"{df['pm25'].mean():.1f} µg/m³")
        st.metric("Ø PM10", f"{df['pm10'].mean():.1f} µg/m³")
        st.metric("Ø Temperatur", f"{df['temperature'].mean():.1f} °C" if df['temperature'].notna().any() else "–")
        st.metric("Ø Luftfeuchtigkeit", f"{df['humidity'].mean():.1f} %" if df['humidity'].notna().any() else "–")
    else:
        st.info("Bitte auf «Daten aktualisieren» klicken.")

    st.markdown("---")
    st.subheader("IQAir")
    if iqair:
        st.metric("AQI (US)", iqair.get("aqi_us", "–"))
        st.metric("Hauptpollutant", iqair.get("main_pollutant", "–"))
        st.metric("Temperatur", f"{iqair.get('temperature', '–')} °C")
        st.metric("Luftfeuchtigkeit", f"{iqair.get('humidity', '–')} %")
        st.metric("Luftdruck", f"{iqair.get('pressure', '–')} hPa")
    else:
        st.info("Keine IQAir-Daten geladen.")

        # Alert-System
st.subheader("⚠️ Luftqualitäts-Warnung")

alert_text = create_alert_message(city, fig_pm25, avg_pm10)
st.markdown(alert_text)

# Détail
col_a, col_b = st.columns(2)
with col_a:
    info25 = get_pm25_level(avg_pm25)
    st.metric("PM2.5 Status", f"{info25['emoji']} {info25['level']}")
with col_b:
    info10 = get_pm10_level(avg_pm10)
    st.metric("PM10 Status", f"{info10['emoji']} {info10['level']}")

# ========== Graphiques ==========
if not df.empty:
    st.markdown("---")
    st.subheader("Diagramme")

    tab1, tab2, tab3 = st.tabs(["Verteilung PM", "Temperatur", "PM vs Temperatur"])

    with tab1:
        col_a, col_b = st.columns(2)

        with col_a:
            fig_pm25 = px.histogram(
                df.dropna(subset=["pm25"]),
                x="pm25",
                nbins=30,
                title="Verteilung PM2.5",
                labels={"pm25": "PM2.5 (µg/m³)"},
                color_discrete_sequence=["#1f77b4"]
            )
            st.plotly_chart(fig_pm25, use_container_width=True)

        with col_b:
            fig_pm10 = px.histogram(
                df.dropna(subset=["pm10"]),
                x="pm10",
                nbins=30,
                title="Verteilung PM10",
                labels={"pm10": "PM10 (µg/m³)"},
                color_discrete_sequence=["#ff7f0e"]
            )
            st.plotly_chart(fig_pm10, use_container_width=True)

    with tab2:
        if df["temperature"].notna().any():
            fig_temp = px.histogram(
                df.dropna(subset=["temperature"]),
                x="temperature",
                nbins=20,
                title="Verteilung der Temperatur",
                labels={"temperature": "Temperatur (°C)"},
                color_discrete_sequence=["#2ca02c"]
            )
            st.plotly_chart(fig_temp, use_container_width=True)
        else:
            st.info("Keine Temperaturdaten verfügbar.")

    with tab3:
        df_scatter = df.dropna(subset=["pm25", "temperature"])
        if not df_scatter.empty:
            fig_scatter = px.scatter(
                df_scatter,
                x="temperature",
                y="pm25",
                title="PM2.5 in Abhängigkeit von der Temperatur",
                labels={"temperature": "Temperatur (°C)", "pm25": "PM2.5 (µg/m³)"},
                trendline="ols",
                color_discrete_sequence=["#d62728"]
            )
            st.plotly_chart(fig_scatter, use_container_width=True)
        else:
            st.info("Nicht genügend verknüpfte Daten für dieses Diagramm.")

st.markdown("---")
st.caption("Datenquellen: Sensor.Community + IQAir | Projekt: Feinstaub-Monitoring Deutschland")