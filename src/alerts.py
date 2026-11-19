def get_pm25_level(value: float) -> dict:
    """Gibt Warnstufe und Farbe für PM2.5 zurück (basierend auf WHO/EU Empfehlungen)."""
    if value is None:
        return {"level": "Keine Daten", "color": "gray", "emoji": "⚪"}
    
    if value <= 10:
        return {"level": "Gut", "color": "green", "emoji": "🟢"}
    elif value <= 20:
        return {"level": "Mäßig", "color": "orange", "emoji": "🟠"}
    elif value <= 25:
        return {"level": "Ungesund für empfindliche Gruppen", "color": "red", "emoji": "🔴"}
    else:
        return {"level": "Ungesund", "color": "purple", "emoji": "🟣"}


def get_pm10_level(value: float) -> dict:
    """Gibt Warnstufe und Farbe für PM10 zurück."""
    if value is None:
        return {"level": "Keine Daten", "color": "gray", "emoji": "⚪"}
    
    if value <= 20:
        return {"level": "Gut", "color": "green", "emoji": "🟢"}
    elif value <= 40:
        return {"level": "Mäßig", "color": "orange", "emoji": "🟠"}
    elif value <= 50:
        return {"level": "Ungesund für empfindliche Gruppen", "color": "red", "emoji": "🔴"}
    else:
        return {"level": "Ungesund", "color": "purple", "emoji": "🟣"}


def create_alert_message(city: str, pm25: float, pm10: float) -> str:
    """Erstellt eine klare Warnmeldung."""
    pm25_info = get_pm25_level(pm25)
    pm10_info = get_pm10_level(pm10)

    # Die schlechtere Stufe gewinnt
    levels_order = ["Gut", "Mäßig", "Ungesund für empfindliche Gruppen", "Ungesund", "Keine Daten"]
    
    worst = pm25_info
    if levels_order.index(pm10_info["level"]) > levels_order.index(pm25_info["level"]):
        worst = pm10_info

    if worst["level"] == "Gut":
        return f"{worst['emoji']} **{city}**: Luftqualität ist gut."
    elif worst["level"] == "Mäßig":
        return f"{worst['emoji']} **{city}**: Mäßige Belastung – empfindliche Personen sollten lange Outdoor-Aktivitäten vermeiden."
    elif worst["level"] == "Ungesund für empfindliche Gruppen":
        return f"{worst['emoji']} **Warnung {city}**: Erhöhte Belastung – Kinder, Senioren und Personen mit Atemwegserkrankungen sollten sich schützen."
    elif worst["level"] == "Ungesund":
        return f"{worst['emoji']} **Alarm {city}**: Hohe Feinstaubbelastung – Outdoor-Aktivitäten reduzieren!"
    else:
        return f"⚪ **{city}**: Keine aktuellen Daten verfügbar."