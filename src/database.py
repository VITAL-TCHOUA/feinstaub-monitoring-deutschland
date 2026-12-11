import sqlite3
from pathlib import Path
from src.config import DB_PATH, DATA_DIR

def init_db():
    """Initialisiert die SQLite-Datenbank und erstellt die Tabellen."""
    DATA_DIR.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()

    # Tabelle für Sensoren
    cur.execute("""
    CREATE TABLE IF NOT EXISTS sensors (
        sensor_id INTEGER PRIMARY KEY,
        location_id INTEGER,
        city TEXT,
        lat REAL,
        lon REAL,
        altitude REAL,
        sensor_type TEXT,
        country TEXT
    )
    """)

    # Tabelle für Messungen (detailliert)
    cur.execute("""
    CREATE TABLE IF NOT EXISTS measurements (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        sensor_id INTEGER,
        timestamp TEXT,
        pm10 REAL,
        pm25 REAL,
        temperature REAL,
        humidity REAL,
        pressure REAL,
        source TEXT,
        FOREIGN KEY (sensor_id) REFERENCES sensors(sensor_id)
    )
    """)

    # NEUE Tabelle : Snapshots par ville (pour l'historique)
    cur.execute("""
    CREATE TABLE IF NOT EXISTS city_snapshots (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        city TEXT NOT NULL,
        fetched_at TEXT NOT NULL,
        avg_pm25 REAL,
        avg_pm10 REAL,
        avg_temperature REAL,
        avg_humidity REAL,
        sensor_count INTEGER,
        sensors_with_weather INTEGER
    )
    """)

    # Indizes
    cur.execute("CREATE INDEX IF NOT EXISTS idx_meas_sensor_time ON measurements(sensor_id, timestamp)")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_meas_time ON measurements(timestamp)")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_sensors_city ON sensors(city)")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_snapshots_city_time ON city_snapshots(city, fetched_at)")

    conn.commit()
    conn.close()
    print(f"Datenbank initialisiert: {DB_PATH}")


def get_connection():
    """Gibt eine Verbindung zur Datenbank zurück."""
    return sqlite3.connect(DB_PATH)