import requests
import pandas as pd
from datetime import datetime
from math import radians, cos, sin, asin, sqrt

from src.config import SENSOR_COMMUNITY_REALTIME_URL, SENSOR_COMMUNITY_TEMP_URL
from src.cities import CITIES
from src.database import init_db, get_connection


def _parse_sensor_item(item, city_name: str, source: str):
    """Extrahiert die relevanten Werte aus einem Sensor-Eintrag."""
    loc = item.get("location", {})
    try:
        lat = float(loc.get("latitude", 0))
        lon = float(loc.get("longitude", 0))
    except (TypeError, ValueError):
        return None

    sensor = item.get("sensor", {})
    sensor_id = sensor.get("id")
    sensor_type = sensor.get("sensor_type", {}).get("name", "unbekannt")

    values = {}
    for v in item.get("sensordatavalues", []):
        if v.get("value") is not None:
            try:
                values[v["value_type"]] = float(v["value"])
            except (TypeError, ValueError):
                continue

    return {
        "sensor_id": sensor_id,
        "location_id": loc.get("id"),
        "city": city_name,
        "lat": lat,
        "lon": lon,
        "altitude": loc.get("altitude"),
        "sensor_type": sensor_type,
        "country": loc.get("country"),
        "timestamp": item.get("timestamp"),
        "pm10": values.get("P1"),
        "pm25": values.get("P2"),
        "temperature": values.get("temperature"),
        "humidity": values.get("humidity"),
        "pressure": values.get("pressure"),
        "source": source
    }


def fetch_realtime_dust(city_name: str) -> pd.DataFrame:
    """Holt PM-Daten (SDS011 etc.)."""
    if city_name not in CITIES:
        raise ValueError(f"Stadt '{city_name}' ist nicht in der Liste.")

    print(f"Lade Feinstaubdaten für {city_name}...")
    response = requests.get(SENSOR_COMMUNITY_REALTIME_URL, timeout=30)
    response.raise_for_status()
    data = response.json()

    bbox = CITIES[city_name]
    records = []

    for item in data:
        parsed = _parse_sensor_item(item, city_name, "sensor.community")
        if not parsed:
            continue
        if not (bbox["lat_min"] <= parsed["lat"] <= bbox["lat_max"] and
                bbox["lon_min"] <= parsed["lon"] <= bbox["lon_max"]):
            continue
        if parsed["pm10"] is None and parsed["pm25"] is None:
            continue
        records.append(parsed)

    df = pd.DataFrame(records)
    print(f"→ {len(df)} Feinstaub-Sensoren gefunden.")
    return df


def fetch_realtime_temp(city_name: str) -> pd.DataFrame:
    """Holt Temperatur / Feuchte / Druck (BME280, DHT22 etc.)."""
    if city_name not in CITIES:
        raise ValueError(f"Stadt '{city_name}' ist nicht in der Liste.")

    print(f"Lade Wetterdaten für {city_name}...")
    response = requests.get(SENSOR_COMMUNITY_TEMP_URL, timeout=30)
    response.raise_for_status()
    data = response.json()

    bbox = CITIES[city_name]
    records = []

    for item in data:
        parsed = _parse_sensor_item(item, city_name, "sensor.community")
        if not parsed:
            continue
        if not (bbox["lat_min"] <= parsed["lat"] <= bbox["lat_max"] and
                bbox["lon_min"] <= parsed["lon"] <= bbox["lon_max"]):
            continue
        if parsed["temperature"] is None and parsed["humidity"] is None and parsed["pressure"] is None:
            continue
        records.append(parsed)

    df = pd.DataFrame(records)
    print(f"→ {len(df)} Wetter-Sensoren gefunden.")
    return df


def fetch_combined(city_name: str) -> pd.DataFrame:
    """
    Holt Feinstaub + Wetterdaten und versucht sie nach Nähe zu verknüpfen.
    """
    df_dust = fetch_realtime_dust(city_name)
    df_temp = fetch_realtime_temp(city_name)

    if df_dust.empty:
        return df_dust

    if df_temp.empty:
        print("Keine Wetterdaten gefunden – nur Feinstaub wird zurückgegeben.")
        return df_dust

    def haversine(lat1, lon1, lat2, lon2):
        R = 6371000  # Meter
        dlat = radians(lat2 - lat1)
        dlon = radians(lon2 - lon1)
        a = sin(dlat/2)**2 + cos(radians(lat1)) * cos(radians(lat2)) * sin(dlon/2)**2
        return 2 * R * asin(sqrt(a))

    enriched = []
    for _, dust in df_dust.iterrows():
        best = None
        best_dist = 99999

        for _, temp in df_temp.iterrows():
            dist = haversine(dust["lat"], dust["lon"], temp["lat"], temp["lon"])
            if dist < best_dist and dist < 150:  # max 150 Meter
                best_dist = dist
                best = temp

        row = dust.to_dict()
        if best is not None:
            row["temperature"] = best["temperature"]
            row["humidity"] = best["humidity"]
            row["pressure"] = best["pressure"]
            row["weather_sensor_id"] = best["sensor_id"]
            row["weather_distance_m"] = round(best_dist, 1)
        else:
            row["temperature"] = None
            row["humidity"] = None
            row["pressure"] = None
            row["weather_sensor_id"] = None
            row["weather_distance_m"] = None

        enriched.append(row)

    df = pd.DataFrame(enriched)
    matched = df["temperature"].notna().sum()
    print(f"→ {matched} von {len(df)} Feinstaub-Sensoren mit Wetterdaten verknüpft.")
    return df


def save_to_database(df: pd.DataFrame):
    """Speichert Sensoren, Messungen und einen Stadt-Snapshot in der Datenbank."""
    if df.empty:
        print("Keine Daten zum Speichern.")
        return

    init_db()
    conn = get_connection()

    # 1. Sensoren aktualisieren
    sensors = df[["sensor_id", "location_id", "city", "lat", "lon",
                  "altitude", "sensor_type", "country"]].drop_duplicates("sensor_id")
    sensors.to_sql("sensors", conn, if_exists="replace", index=False)

    # 2. Messungen anhängen
    measurements = df[["sensor_id", "timestamp", "pm10", "pm25",
                       "temperature", "humidity", "pressure", "source"]].copy()
    measurements.to_sql("measurements", conn, if_exists="append", index=False)

    # 3. Snapshot de la ville (pour l'historique)
    city = df["city"].iloc[0]
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    avg_pm25 = float(df["pm25"].mean()) if "pm25" in df.columns and df["pm25"].notna().any() else None
    avg_pm10 = float(df["pm10"].mean()) if "pm10" in df.columns and df["pm10"].notna().any() else None
    avg_temp = float(df["temperature"].mean()) if "temperature" in df.columns and df["temperature"].notna().any() else None
    avg_hum = float(df["humidity"].mean()) if "humidity" in df.columns and df["humidity"].notna().any() else None
    sensor_count = len(df)
    sensors_with_weather = int(df["temperature"].notna().sum()) if "temperature" in df.columns else 0

    cur = conn.cursor()
    cur.execute("""
        INSERT INTO city_snapshots 
        (city, fetched_at, avg_pm25, avg_pm10, avg_temperature, avg_humidity, sensor_count, sensors_with_weather)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, (city, now, avg_pm25, avg_pm10, avg_temp, avg_hum, sensor_count, sensors_with_weather))

    conn.commit()
    conn.close()
    print("Daten und Snapshot erfolgreich in der Datenbank gespeichert.")


def get_city_history(city_name: str, hours: int = 24) -> pd.DataFrame:
    """
    Récupère l'historique des moyennes d'une ville.
    
    hours = 24  → dernières 24 heures
    hours = 168 → 7 jours
    """
    init_db()
    conn = get_connection()

    query = """
        SELECT fetched_at, avg_pm25, avg_pm10, avg_temperature, avg_humidity, sensor_count
        FROM city_snapshots
        WHERE city = ?
          AND fetched_at >= datetime('now', ?)
        ORDER BY fetched_at ASC
    """
    df = pd.read_sql_query(query, conn, params=(city_name, f"-{hours} hours"))
    conn.close()

    if not df.empty:
        df["fetched_at"] = pd.to_datetime(df["fetched_at"])

    return df