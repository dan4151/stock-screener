#!/usr/bin/env python3
"""
Simple screener backtest.
Looks at historical scores and compares forward returns.

Usage:
    cd stock-screener
    python -m scripts.backtest_screener --lookforward 30
"""
import sys
import os
import argparse
import logging
from datetime import date, timedelta

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pandas as pd
from backend.database import get_db, ScreenerScore, Price

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s — %(message)s")
logger = logging.getLogger(__name__)


def backtest(lookforward_days: int = 30, min_score: float = 70):
    """
    For each past score, calculate the forward return over lookforward_days.
    Report average forward return by score bucket.
    """
    with get_db() as db:
        scores = db.query(ScreenerScore).filter(
            ScreenerScore.composite_score >= min_score
        ).order_by(ScreenerScore.date).all()

    if not scores:
        logger.error("No scores found in database. Run seed_universe.py first.")
        return

    results = []
    for s in scores:
        target_date = s.date + timedelta(days=lookforward_days)
        with get_db() as db:
            entry_price_row = db.query(Price).filter(
                Price.ticker == s.ticker,
                Price.date >= s.date,
            ).order_by(Price.date.asc()).first()

            exit_price_row = db.query(Price).filter(
                Price.ticker == s.ticker,
                Price.date <= target_date,
            ).order_by(Price.date.desc()).first()

        if not entry_price_row or not exit_price_row:
            continue
        if entry_price_row.close and exit_price_row.close and entry_price_row.close > 0:
            fwd_return = (exit_price_row.close / entry_price_row.close - 1) * 100
            results.append({
                "ticker": s.ticker,
                "score_date": s.date,
                "composite_score": s.composite_score,
                "entry_price": entry_price_row.close,
                "exit_price": exit_price_row.close,
                "forward_return_pct": round(fwd_return, 2),
            })

    if not results:
        logger.warning("No results with complete price data.")
        return

    df = pd.DataFrame(results)

    # Score buckets
    df["score_bucket"] = pd.cut(
        df["composite_score"],
        bins=[min_score, 75, 85, 95, 101],
        labels=[f"{min_score}-75", "75-85", "85-95", "95-100"],
    )

    print(f"\n=== Backtest Results: {lookforward_days}-day forward returns ===")
    print(f"Stocks scored above {min_score}: {len(df)}\n")

    summary = df.groupby("score_bucket", observed=True)["forward_return_pct"].agg(
        count="count",
        mean="mean",
        median="median",
        win_rate=lambda x: (x > 0).mean() * 100,
    ).round(2)
    print(summary.to_string())

    print(f"\nOverall average return: {df['forward_return_pct'].mean():.1f}%")
    print(f"Win rate: {(df['forward_return_pct'] > 0).mean()*100:.0f}%")
    print(f"Best performer: {df.loc[df['forward_return_pct'].idxmax(), 'ticker']} "
          f"(+{df['forward_return_pct'].max():.1f}%)")
    print(f"Worst performer: {df.loc[df['forward_return_pct'].idxmin(), 'ticker']} "
          f"({df['forward_return_pct'].min():.1f}%)")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--lookforward", type=int, default=30)
    parser.add_argument("--min_score", type=float, default=70)
    args = parser.parse_args()
    backtest(args.lookforward, args.min_score)
