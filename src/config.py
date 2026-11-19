from pathlib import Path
from dotenv import load_dotenv
import os

# Lade Umgebungsvariablen aus .env
load_dotenv()

# Pfade
BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
RAW_DIR = DATA_DIR / "raw"
DB_PATH = DATA_DIR / "feinstaub.db"

# API Keys
IQAIR_API_KEY = os.getenv("IQAIR_API_KEY")

# Debug
DEBUG = os.getenv("DEBUG", "False").lower() == "true"

# IQAir API Basis-URL
IQAIR_BASE_URL = "https://api.airvisual.com/v2"

# Sensor.Community
SENSOR_COMMUNITY_REALTIME_URL = "https://data.sensor.community/static/v2/data.dust.min.json"
SENSOR_COMMUNITY_ARCHIVE_URL = "https://archive.sensor.community"
SENSOR_COMMUNITY_TEMP_URL = "https://data.sensor.community/static/v2/data.temp.min.json"