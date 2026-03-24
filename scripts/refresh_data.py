#!/usr/bin/env python3
"""
Manual data refresh script.
Run after market close to update prices, fundamentals, and re-score.

Usage:
    cd stock-screener
    python -m scripts.refresh_data [--prices] [--fundamentals] [--insider] [--earnings] [--score]
    # No flags = refresh everything
"""
import sys
import os
import argparse
import logging

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from backend.database import get_db
from backend.data.universe import get_active_tickers
from backend.data.fetcher import fetch_and_save_prices, fetch_and_save_fundamentals
from backend.data.insider import fetch_and_save_insider_data
from backend.data.earnings import fetch_and_save_earnings
from backend.analysis.scorer import score_all_tickers

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s — %(message)s",
)
logger = logging.getLogger(__name__)


def main():
    parser = argparse.ArgumentParser(description="Refresh stock screener data")
    parser.add_argument("--prices", action="store_true")
    parser.add_argument("--fundamentals", action="store_true")
    parser.add_argument("--insider", action="store_true")
    parser.add_argument("--earnings", action="store_true")
    parser.add_argument("--score", action="store_true")
    parser.add_argument("--ticker", type=str, help="Refresh single ticker only")
    args = parser.parse_args()

    all_tasks = not any([args.prices, args.fundamentals, args.insider, args.earnings, args.score])

    with get_db() as db:
        if args.ticker:
            tickers = [args.ticker.upper()]
        else:
            tickers = get_active_tickers(db)

    logger.info(f"Refreshing {len(tickers)} tickers")

    if all_tasks or args.prices:
        logger.info("Refreshing prices...")
        fetch_and_save_prices(tickers)

    if all_tasks or args.fundamentals:
        logger.info("Refreshing fundamentals...")
        fetch_and_save_fundamentals(tickers)

    if all_tasks or args.insider:
        logger.info("Refreshing insider data...")
        fetch_and_save_insider_data(tickers)

    if all_tasks or args.earnings:
        logger.info("Refreshing earnings estimates...")
        fetch_and_save_earnings(tickers)

    if all_tasks or args.score:
        logger.info("Re-scoring all tickers...")
        score_all_tickers(tickers)

    logger.info("Refresh complete.")


if __name__ == "__main__":
    main()
