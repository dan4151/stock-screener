import os
from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./stock_screener.db")

MIN_MARKET_CAP = float(os.getenv("MIN_MARKET_CAP", 300_000_000))
MAX_MARKET_CAP = float(os.getenv("MAX_MARKET_CAP", 10_000_000_000))
MAX_UNIVERSE_SIZE = int(os.getenv("MAX_UNIVERSE_SIZE", 2000))

BATCH_SIZE = int(os.getenv("BATCH_SIZE", 50))
BATCH_DELAY_SECONDS = float(os.getenv("BATCH_DELAY_SECONDS", 2.0))

REFRESH_CRON_HOUR = int(os.getenv("REFRESH_CRON_HOUR", 18))
REFRESH_CRON_MINUTE = int(os.getenv("REFRESH_CRON_MINUTE", 30))

LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")

# Scoring weights
WEIGHTS = {
    "revision": 0.30,
    "fundamental": 0.25,
    "momentum": 0.20,
    "insider": 0.15,
    "risk": 0.10,
}
