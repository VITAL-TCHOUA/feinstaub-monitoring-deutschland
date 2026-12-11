from pathlib import Path
from dotenv import load_dotenv
import os

# Lade Umgebungsvariablen aus .env (pour le développement local)
load_dotenv()

# Pfade
BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
RAW_DIR = DATA_DIR / "raw"
DB_PATH = DATA_DIR / "feinstaub.db"

# ======================
# API Keys
# ======================
def get_iqair_key():
    """Récupère la clé IQAir de façon robuste (local + Streamlit Cloud)."""
    # 1. Essayer Streamlit Secrets
    try:
        import streamlit as st
        if "IQAIR_API_KEY" in st.secrets:
            return st.secrets["IQAIR_API_KEY"]
    except Exception:
        pass

    # 2. Sinon prendre depuis .env / variables d'environnement
    return os.getenv("IQAIR_API_KEY")


IQAIR_API_KEY = get_iqair_key()

# Debug
DEBUG = os.getenv("DEBUG", "False").lower() == "true"

# IQAir API Basis-URL
IQAIR_BASE_URL = "https://api.airvisual.com/v2"

# Sensor.Community
SENSOR_COMMUNITY_REALTIME_URL = "https://data.sensor.community/static/v2/data.dust.min.json"
SENSOR_COMMUNITY_ARCHIVE_URL = "https://archive.sensor.community"
SENSOR_COMMUNITY_TEMP_URL = "https://data.sensor.community/static/v2/data.temp.min.json"