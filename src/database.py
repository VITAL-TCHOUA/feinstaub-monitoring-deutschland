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

    # Tabelle für Messungen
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

    # Indizes für bessere Performance
    cur.execute("CREATE INDEX IF NOT EXISTS idx_meas_sensor_time ON measurements(sensor_id, timestamp)")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_meas_time ON measurements(timestamp)")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_sensors_city ON sensors(city)")

    conn.commit()
    conn.close()
    print(f"Datenbank initialisiert: {DB_PATH}")


def get_connection():
    """Gibt eine Verbindung zur Datenbank zurück."""
    return sqlite3.connect(DB_PATH)