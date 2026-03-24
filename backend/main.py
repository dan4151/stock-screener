"""
FastAPI application entry point.
"""
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from apscheduler.schedulers.background import BackgroundScheduler

from backend.database import init_db
from backend.api.routes import router
from backend.config import REFRESH_CRON_HOUR, REFRESH_CRON_MINUTE, LOG_LEVEL

logging.basicConfig(
    level=getattr(logging, LOG_LEVEL),
    format="%(asctime)s %(levelname)s %(name)s — %(message)s",
)
logger = logging.getLogger(__name__)

scheduler = BackgroundScheduler()


def scheduled_refresh():
    """Called by APScheduler after market close."""
    try:
        from backend.database import get_db
        from backend.data.universe import get_active_tickers
        from backend.data.fetcher import fetch_and_save_prices, fetch_and_save_fundamentals
        from backend.data.insider import fetch_and_save_insider_data
        from backend.data.earnings import fetch_and_save_earnings
        from backend.analysis.scorer import score_all_tickers

        with get_db() as db:
            tickers = get_active_tickers(db)

        logger.info(f"Scheduled refresh: {len(tickers)} tickers")
        fetch_and_save_prices(tickers)
        fetch_and_save_fundamentals(tickers)
        fetch_and_save_insider_data(tickers)
        fetch_and_save_earnings(tickers)
        score_all_tickers(tickers)
        logger.info("Scheduled refresh complete")
    except Exception as e:
        logger.error(f"Scheduled refresh failed: {e}", exc_info=True)


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Initializing database...")
    init_db()

    # Schedule daily refresh (weekdays at configured time)
    scheduler.add_job(
        scheduled_refresh,
        trigger="cron",
        day_of_week="mon-fri",
        hour=REFRESH_CRON_HOUR,
        minute=REFRESH_CRON_MINUTE,
        timezone="America/New_York",
        id="daily_refresh",
        replace_existing=True,
    )
    scheduler.start()
    logger.info(f"Scheduler started — daily refresh at {REFRESH_CRON_HOUR}:{REFRESH_CRON_MINUTE:02d} ET")

    yield

    scheduler.shutdown()
    logger.info("Scheduler stopped")


app = FastAPI(
    title="Stock Screener API",
    description="Small/mid-cap US stock screening with composite signals",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173", "http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router, prefix="/api")


@app.get("/")
def root():
    return {"status": "ok", "message": "Stock Screener API — visit /docs for API documentation"}
