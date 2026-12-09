
import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parents[1]

load_dotenv(BASE_DIR / ".env")

DATABASE_URL = os.getenv("DATABASE_URL")

SIMULATOR_HTTP_URL = os.getenv(
    "SIMULATOR_HTTP_URL",
    "https://beijing-observation-simulator.onrender.com"
)

SIMULATOR_WS_URL = os.getenv(
    "SIMULATOR_WS_URL",
    "wss://beijing-observation-simulator.onrender.com/ws/v1/live"
)

LIVE_LATEST_URL = f"{SIMULATOR_HTTP_URL}/api/v1/live/latest"
LIVE_HISTORY_URL = f"{SIMULATOR_HTTP_URL}/api/v1/live/events"

LOOKBACK_HOURS = 25
BUFFER_HOURS = 168
FORECAST_HORIZON_HOURS = 1

POLL_INTERVAL_SECONDS = 5
RECONNECT_INITIAL_SECONDS = 1
RECONNECT_MAX_SECONDS = 60
HTTP_TIMEOUT_SECONDS = 15

STATIONS = [
    "Aotizhongxin",
    "Changping",
    "Dingling",
    "Dongsi",
    "Guanyuan",
    "Gucheng",
    "Huairou",
    "Nongzhanguan",
    "Shunyi",
    "Tiantan",
    "Wanliu",
    "Wanshouxigong",
]
