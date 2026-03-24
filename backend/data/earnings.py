"""
Earnings estimate and revision data fetcher.
Uses yfinance eps_revisions and earnings_estimate.
"""
import logging
import time
from datetime import date
from typing import List, Optional

import yfinance as yf
import pandas as pd

from backend.config import BATCH_SIZE, BATCH_DELAY_SECONDS
from backend.database import get_db, EarningsEstimate

logger = logging.getLogger(__name__)


def fetch_earnings_estimates(ticker_sym: str) -> List[dict]:
    records = []
    today = date.today()
    try:
        ticker = yf.Ticker(ticker_sym)

        # Earnings estimate (current/next quarter, current year)
        try:
            est = ticker.earnings_estimate
            if est is not None and not est.empty:
                period_map = {
                    "0q": "current_quarter",
                    "+1q": "next_quarter",
                    "0y": "current_year",
                    "+1y": "next_year",
                }
                for period_key, period_name in period_map.items():
                    if period_key in est.index:
                        row = est.loc[period_key]
                        records.append({
                            "ticker": ticker_sym,
                            "date": today,
                            "period": period_name,
                            "consensus_eps": _safe_float(row.get("avg")),
                            "num_revisions_up": None,
                            "num_revisions_down": None,
                            "eps_estimate_30d_ago": _safe_float(row.get("30daysAgo")),
                            "eps_estimate_60d_ago": _safe_float(row.get("60daysAgo")),
                        })
        except Exception as e:
            logger.debug(f"earnings_estimate failed for {ticker_sym}: {e}")

        # EPS revisions (up/down counts)
        try:
            rev = ticker.eps_revisions
            if rev is not None and not rev.empty:
                period_map = {
                    "0q": "current_quarter",
                    "+1q": "next_quarter",
                    "0y": "current_year",
                }
                for period_key, period_name in period_map.items():
                    if period_key in rev.index:
                        row = rev.loc[period_key]
                        # Find matching record or create new
                        match = next((r for r in records if r["period"] == period_name), None)
                        ups_7d = _safe_int(row.get("upLast7days"))
                        downs_7d = _safe_int(row.get("downLast7days"))
                        ups_30d = _safe_int(row.get("upLast30days"))
                        downs_30d = _safe_int(row.get("downLast30days"))
                        # Use 30d counts as primary
                        if match:
                            match["num_revisions_up"] = ups_30d
                            match["num_revisions_down"] = downs_30d
                        else:
                            records.append({
                                "ticker": ticker_sym,
                                "date": today,
                                "period": period_name,
                                "consensus_eps": None,
                                "num_revisions_up": ups_30d,
                                "num_revisions_down": downs_30d,
                                "eps_estimate_30d_ago": None,
                                "eps_estimate_60d_ago": None,
                            })
        except Exception as e:
            logger.debug(f"eps_revisions failed for {ticker_sym}: {e}")

    except Exception as e:
        logger.warning(f"Earnings fetch failed for {ticker_sym}: {e}")
    return records


def save_earnings_estimates(records: List[dict]):
    if not records:
        return
    with get_db() as db:
        for r in records:
            existing = db.query(EarningsEstimate).filter(
                EarningsEstimate.ticker == r["ticker"],
                EarningsEstimate.date == r["date"],
                EarningsEstimate.period == r["period"],
            ).first()
            if existing:
                existing.consensus_eps = r["consensus_eps"]
                existing.num_revisions_up = r["num_revisions_up"]
                existing.num_revisions_down = r["num_revisions_down"]
                existing.eps_estimate_30d_ago = r["eps_estimate_30d_ago"]
                existing.eps_estimate_60d_ago = r["eps_estimate_60d_ago"]
            else:
                db.add(EarningsEstimate(**r))
        db.commit()


def fetch_and_save_earnings(tickers: List[str]):
    for i in range(0, len(tickers), BATCH_SIZE):
        batch = tickers[i: i + BATCH_SIZE]
        logger.info(f"Fetching earnings estimates batch {i // BATCH_SIZE + 1}")
        for sym in batch:
            try:
                records = fetch_earnings_estimates(sym)
                save_earnings_estimates(records)
            except Exception as e:
                logger.warning(f"Earnings save failed for {sym}: {e}")
        if i + BATCH_SIZE < len(tickers):
            time.sleep(BATCH_DELAY_SECONDS)


def get_revision_data(ticker_sym: str) -> dict:
    """Return latest revision data for a ticker."""
    today = date.today()
    with get_db() as db:
        records = db.query(EarningsEstimate).filter(
            EarningsEstimate.ticker == ticker_sym,
        ).order_by(EarningsEstimate.date.desc()).limit(10).all()

    if not records:
        return {}

    result = {}
    for r in records:
        if r.period not in result:
            result[r.period] = {
                "consensus_eps": r.consensus_eps,
                "num_revisions_up": r.num_revisions_up,
                "num_revisions_down": r.num_revisions_down,
                "eps_estimate_30d_ago": r.eps_estimate_30d_ago,
                "eps_estimate_60d_ago": r.eps_estimate_60d_ago,
            }
    return result


def _safe_float(val) -> Optional[float]:
    try:
        f = float(val)
        return None if pd.isna(f) else f
    except (TypeError, ValueError):
        return None


def _safe_int(val) -> Optional[int]:
    try:
        f = float(val)
        return None if pd.isna(f) else int(f)
    except (TypeError, ValueError):
        return None
