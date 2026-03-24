#!/usr/bin/env python3
"""
Initial data population script.
Run once to seed the database with universe, prices, fundamentals, and scores.

Usage:
    cd stock-screener
    python -m scripts.seed_universe
"""
import sys
import os
import logging
import time

# Ensure project root is in path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from backend.database import init_db, get_db
from backend.data.universe import fetch_universe_tickers, sync_universe, get_active_tickers
from backend.data.fetcher import fetch_and_save_prices, fetch_and_save_fundamentals
from backend.data.insider import fetch_and_save_insider_data
from backend.data.earnings import fetch_and_save_earnings
from backend.analysis.scorer import score_all_tickers

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s — %(message)s",
    handlers=[logging.StreamHandler()],
)
logger = logging.getLogger(__name__)


def main():
    logger.info("=" * 60)
    logger.info("Stock Screener — Initial Data Seed")
    logger.info("This will take 20-45 minutes for a full universe.")
    logger.info("=" * 60)

    # Step 1: Initialize DB
    logger.info("Step 1/6: Initializing database...")
    init_db()

    # Step 2: Fetch and sync universe
    logger.info("Step 2/6: Fetching stock universe...")
    tickers = fetch_universe_tickers()
    logger.info(f"Found {len(tickers)} candidate tickers")
    sync_universe(tickers)

    # Get active tickers post-filter
    with get_db() as db:
        active = get_active_tickers(db)
    logger.info(f"Active universe: {len(active)} tickers after market cap filter")

    if not active:
        logger.error("No active tickers — check internet connection and try again.")
        sys.exit(1)

    # Step 3: Price history
    logger.info("Step 3/6: Fetching 2-year price history...")
    fetch_and_save_prices(active)

    # Step 4: Fundamentals
    logger.info("Step 4/6: Fetching fundamentals...")
    fetch_and_save_fundamentals(active)

    # Step 5: Insider transactions
    logger.info("Step 5/6: Fetching insider transactions...")
    fetch_and_save_insider_data(active)

    # Step 6: Earnings estimates
    logger.info("Step 6/6: Fetching earnings estimates and scoring...")
    fetch_and_save_earnings(active)
    score_all_tickers(active)

    logger.info("=" * 60)
    logger.info(f"Seed complete! {len(active)} stocks loaded and scored.")
    logger.info("Start the app with: uvicorn backend.main:app --reload --port 8000")
    logger.info("=" * 60)


if __name__ == "__main__":
    main()
