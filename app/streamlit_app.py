import sys
from pathlib import Path
sys.path.append(str(Path(__file__).resolve().parent.parent))

import streamlit as st
import pandas as pd
import folium
from streamlit_folium import st_folium
import plotly.express as px
from datetime import datetime

from src.cities import CITIES
from src.data_fetcher import fetch_combined, save_to_database
from src.iqair import get_city_data, parse_iqair_data
from src.alerts import get_pm25_level, get_pm10_level, create_alert_message


# ==================== CONFIG ====================
st.set_page_config(
    page_title="Feinstaub-Monitoring Deutschland",
    page_icon="🌫️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ==================== STYLE ====================
st.markdown("""
<style>
    .stApp {
        background-color: #0B1120;
    }
    .main-title {
        font-size: 2.2rem;
        font-weight: 700;
        color: #F8FAFC;
        margin-bottom: 0.2rem;
    }
    .subtitle {
        color: #94A3B8;
        font-size: 1rem;
        margin-bottom: 1.5rem;
    }
    div[data-testid="stMetric"] {
        background: linear-gradient(145deg, #1E293B, #0F172A);
        border: 1px solid #334155;
        border-radius: 14px;
        padding: 16px 18px;
    }
    div[data-testid="stMetricValue"] {
        font-size: 1.5rem;
        color: #F1F5F9;
    }
    div[data-testid="stMetricLabel"] {
        color: #94A3B8;
    }
    .alert-card {
        padding: 1.1rem 1.3rem;
        border-radius: 12px;
        margin: 0.8rem 0 1.2rem 0;
        font-size: 1.05rem;
        border-left: 5px solid #fff;
    }
    section[data-testid="stSidebar"] {
        background-color: #0F172A;
    }
</style>
""", unsafe_allow_html=True)


# ==================== HEADER ====================
st.markdown('<p class="main-title">🌫️ Feinstaub-Monitoring Deutschland</p>', unsafe_allow_html=True)
st.markdown('<p class="subtitle">Interaktive Visualisierung von Feinstaub- und Wetterdaten</p>', unsafe_allow_html=True)


# ==================== SIDEBAR ====================
with st.sidebar:
    st.header("⚙️ Einstellungen")

    city = st.selectbox(
        "Stadt auswählen",
        options=sorted(CITIES.keys()),
        index=sorted(CITIES.keys()).index("Stuttgart") if "Stuttgart" in CITIES else 0
    )

    pollutant = st.radio(
        "Schadstoff anzeigen",
        options=["PM2.5", "PM10"],
        horizontal=True
    )

    st.markdown("---")

    if st.button("🔄 Daten aktualisieren", type="primary", width="stretch"):
        with st.spinner(f"Lade Daten für {city}..."):
            try:
                df = fetch_combined(city)
                save_to_database(df)
                st.session_state["last_df"] = df
                st.session_state["last_update"] = datetime.now()

                # IQAir (optionnel)
                try:
                    iqair_raw = get_city_data(city)
                    iqair = parse_iqair_data(iqair_raw, city) if iqair_raw else {}
                except Exception:
                    iqair = {}
                st.session_state["iqair"] = iqair

                if not df.empty:
                    wetter_count = int(df["temperature"].notna().sum()) if "temperature" in df.columns else 0
                    st.success(f"✅ {len(df)} Sensoren · {wetter_count} mit Wetterdaten")
                else:
                    st.warning(f"⚠️ Keine Sensoren für {city} gefunden")

            except Exception as e:
                st.error("Verbindungsfehler beim Laden der Daten.")
                st.caption(f"Details: {type(e).__name__}: {e}")

    # Affichage dernière mise à jour
    if "last_update" in st.session_state:
        st.caption(f"Letzte Aktualisierung: {st.session_state['last_update'].strftime('%H:%M:%S')}")

    st.markdown("---")
    st.caption("**Datenquellen**")
    st.caption("• Sensor.Community")
    st.caption("• IQAir AirVisual")


# ==================== DATA ====================
df = st.session_state.get("last_df", pd.DataFrame())
iqair = st.session_state.get("iqair", {})

avg_pm25 = df["pm25"].mean() if not df.empty and "pm25" in df.columns else None
avg_pm10 = df["pm10"].mean() if not df.empty and "pm10" in df.columns else None


# ==================== ALERT ====================
st.subheader("⚠️ Luftqualitäts-Status")

if avg_pm25 is not None or avg_pm10 is not None:
    alert_text = create_alert_message(city, avg_pm25, avg_pm10)
    info25 = get_pm25_level(avg_pm25)

    color_map = {
        "green": "#166534",
        "orange": "#9A3412",
        "red": "#991B1B",
        "purple": "#6B21A8",
        "gray": "#374151"
    }
    bg = color_map.get(info25.get("color", "gray"), "#374151")

    st.markdown(
        f'<div class="alert-card" style="background-color:{bg};">{alert_text}</div>',
        unsafe_allow_html=True
    )

    c1, c2 = st.columns(2)
    with c1:
        info = get_pm25_level(avg_pm25)
        st.metric("PM2.5 Status", f"{info.get('emoji', '')} {info.get('level', '–')}")
    with c2:
        info = get_pm10_level(avg_pm10)
        st.metric("PM10 Status", f"{info.get('emoji', '')} {info.get('level', '–')}")
else:
    st.info("Bitte zuerst auf **Daten aktualisieren** klicken.")


# ==================== MAP + METRICS ====================
st.markdown("---")

col_left, col_map, col_right = st.columns([1, 2.2, 1])

# ----- GAUCHE : Sensor.Community -----
with col_left:
    st.subheader("📡 Sensor.Community")
    if not df.empty:
        st.metric("Sensoren aktiv", len(df))
        wetter = int(df["temperature"].notna().sum()) if "temperature" in df.columns else 0
        st.metric("Mit Wetterdaten", wetter)
        st.metric("Ø PM2.5", f"{avg_pm25:.1f} µg/m³" if avg_pm25 is not None else "–")
        st.metric("Ø PM10", f"{avg_pm10:.1f} µg/m³" if avg_pm10 is not None else "–")

        if "temperature" in df.columns and df["temperature"].notna().any():
            st.metric("Ø Temperatur", f"{df['temperature'].mean():.1f} °C")
        else:
            st.metric("Ø Temperatur", "–")

        if "humidity" in df.columns and df["humidity"].notna().any():
            st.metric("Ø Luftfeuchtigkeit", f"{df['humidity'].mean():.1f} %")
        else:
            st.metric("Ø Luftfeuchtigkeit", "–")
    else:
        st.info("Keine Daten geladen.")

# ----- MILIEU : Carte -----
with col_map:
    st.subheader(f"🗺️ Karte – {city}")
    center = CITIES[city]["center"]
    m = folium.Map(location=center, zoom_start=12, tiles="OpenStreetMap")

    if not df.empty:
        for _, row in df.iterrows():
            value = row.get("pm25") if pollutant == "PM2.5" else row.get("pm10")
            if pd.isna(value):
                continue

            if value <= 10:
                color = "#22C55E"
            elif value <= 20:
                color = "#F59E0B"
            else:
                color = "#EF4444"

            popup = f"""
            <b>Sensor {row.get('sensor_id', '–')}</b><br>
            PM2.5: {row.get('pm25', '–')}<br>
            PM10: {row.get('pm10', '–')}<br>
            Temp: {row.get('temperature', '–')} °C<br>
            Feuchte: {row.get('humidity', '–')} %
            """
            folium.CircleMarker(
                location=[row["lat"], row["lon"]],
                radius=8,
                color=color,
                fill=True,
                fill_color=color,
                fill_opacity=0.8,
                popup=folium.Popup(popup, max_width=230)
            ).add_to(m)

    st_folium(m, width=None, height=460)

# ----- DROITE : IQAir -----
with col_right:
    st.subheader("🌍 IQAir")
    if iqair:
        st.metric("AQI (US)", iqair.get("aqi_us", "–"))
        st.metric("Hauptpollutant", iqair.get("main_pollutant", "–"))
        st.metric("Temperatur", f"{iqair.get('temperature', '–')} °C")
        st.metric("Luftfeuchtigkeit", f"{iqair.get('humidity', '–')} %")
        st.metric("Luftdruck", f"{iqair.get('pressure', '–')} hPa")
    else:
        st.info("Keine IQAir-Daten.\n\n(API-Key fehlt oder Stadt nicht verfügbar)")


# ==================== CHARTS ====================
if not df.empty:
    st.markdown("---")
    st.subheader("📊 Diagramme")

    tab1, tab2, tab3 = st.tabs(["Verteilung PM", "Temperatur", "PM vs Temperatur"])

    with tab1:
        c1, c2 = st.columns(2)
        with c1:
            if "pm25" in df.columns and df["pm25"].notna().any():
                fig = px.histogram(
                    df.dropna(subset=["pm25"]),
                    x="pm25",
                    nbins=30,
                    title="Verteilung PM2.5",
                    labels={"pm25": "PM2.5 (µg/m³)"},
                    color_discrete_sequence=["#3B82F6"]
                )
                fig.update_layout(template="plotly_dark", paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)")
                st.plotly_chart(fig, width="stretch")
        with c2:
            if "pm10" in df.columns and df["pm10"].notna().any():
                fig = px.histogram(
                    df.dropna(subset=["pm10"]),
                    x="pm10",
                    nbins=30,
                    title="Verteilung PM10",
                    labels={"pm10": "PM10 (µg/m³)"},
                    color_discrete_sequence=["#F59E0B"]
                )
                fig.update_layout(template="plotly_dark", paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)")
                st.plotly_chart(fig, width="stretch")

    with tab2:
        if "temperature" in df.columns and df["temperature"].notna().any():
            fig = px.histogram(
                df.dropna(subset=["temperature"]),
                x="temperature",
                nbins=20,
                title="Verteilung Temperatur",
                labels={"temperature": "Temperatur (°C)"},
                color_discrete_sequence=["#22C55E"]
            )
            fig.update_layout(template="plotly_dark", paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)")
            st.plotly_chart(fig, width="stretch")
        else:
            st.info("Keine Temperaturdaten verfügbar.")

    with tab3:
        if "pm25" in df.columns and "temperature" in df.columns:
            scatter_df = df.dropna(subset=["pm25", "temperature"])
            if not scatter_df.empty:
                fig = px.scatter(
                    scatter_df,
                    x="temperature",
                    y="pm25",
                    title="PM2.5 vs Temperatur",
                    labels={"temperature": "Temperatur (°C)", "pm25": "PM2.5 (µg/m³)"},
                    trendline="ols",
                    color_discrete_sequence=["#EF4444"]
                )
                fig.update_layout(template="plotly_dark", paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)")
                st.plotly_chart(fig, width="stretch")
            else:
                st.info("Nicht genügend Daten für den Scatterplot.")
        else:
            st.info("Nicht genügend Daten.")


# ==================== FOOTER ====================
st.markdown("---")
st.caption("Datenquellen: Sensor.Community + IQAir  |  Projekt: Feinstaub-Monitoring Deutschland")