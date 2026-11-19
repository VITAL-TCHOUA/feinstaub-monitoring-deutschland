import requests
from src.config import IQAIR_API_KEY, IQAIR_BASE_URL
from src.cities import CITIES


def get_city_data(city: str) -> dict | None:
    """
    Holt aktuelle Luftqualitätsdaten von IQAir über nearest_city.
    """
    if not IQAIR_API_KEY:
        print("Kein IQAir API-Key gefunden.")
        return None

    if city not in CITIES:
        print(f"Stadt '{city}' nicht in der Liste.")
        return None

    lat, lon = CITIES[city]["center"]

    params = {
        "lat": lat,
        "lon": lon,
        "key": IQAIR_API_KEY
    }

    url = f"{IQAIR_BASE_URL}/nearest_city"

    try:
        response = requests.get(url, params=params, timeout=15)
        response.raise_for_status()
        data = response.json()

        if data.get("status") != "success":
            print(f"IQAir Fehler für {city}: {data}")
            return None

        return data.get("data")

    except Exception as e:
        print(f"Fehler beim Abrufen von IQAir-Daten für {city}: {e}")
        return None


def parse_iqair_data(data: dict, city: str) -> dict:
    """
    Wandelt die IQAir-Antwort in ein einheitliches Format um.
    """
    if not data:
        return {}

    current = data.get("current", {})
    pollution = current.get("pollution", {})
    weather = current.get("weather", {})
    location = data.get("location", {})

    # PM-Werte können je nach Plan unterschiedlich strukturiert sein
    pm25 = None
    pm10 = None

    if isinstance(pollution.get("p2"), dict):
        pm25 = pollution["p2"].get("conc")
    if isinstance(pollution.get("p1"), dict):
        pm10 = pollution["p1"].get("conc")

    return {
        "city": city,
        "source": "IQAir",
        "timestamp": pollution.get("ts") or weather.get("ts"),
        "aqi_us": pollution.get("aqius"),
        "main_pollutant": pollution.get("mainus"),
        "pm25": pm25,
        "pm10": pm10,
        "temperature": weather.get("tp"),
        "humidity": weather.get("hu"),
        "pressure": weather.get("pr"),
        "wind_speed": weather.get("ws"),
        "lat": location.get("coordinates", [None, None])[1] if location.get("coordinates") else None,
        "lon": location.get("coordinates", [None, None])[0] if location.get("coordinates") else None,
    }