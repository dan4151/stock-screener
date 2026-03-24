"""
Insider transaction data fetcher.
Primary source: yfinance insider_transactions.
Supplement: SEC EDGAR RSS feed for Form 4 filings.
"""
import logging
import time
from datetime import date, timedelta
from typing import List

import yfinance as yf
import pandas as pd

from backend.config import BATCH_SIZE, BATCH_DELAY_SECONDS
from backend.database import get_db, InsiderTrade

logger = logging.getLogger(__name__)


def _normalize_trade_type(raw: str) -> str:
    if not raw:
        return "Unknown"
    raw = str(raw).upper()
    if "BUY" in raw or "PURCHASE" in raw or "ACQ" in raw:
        return "Buy"
    if "SELL" in raw or "SALE" in raw or "DISP" in raw:
        return "Sell"
    if "OPTION" in raw or "EXERCISE" in raw:
        return "Option Exercise"
    return raw.title()


def fetch_insider_transactions(ticker_sym: str) -> List[dict]:
    trades = []
    try:
        ticker = yf.Ticker(ticker_sym)
        df = ticker.insider_transactions
        if df is None or df.empty:
            return trades

        for _, row in df.iterrows():
            try:
                trade_date = row.get("Start Date") or row.get("Date")
                if hasattr(trade_date, "date"):
                    trade_date = trade_date.date()
                elif isinstance(trade_date, str):
                    trade_date = pd.to_datetime(trade_date).date()

                shares = row.get("Shares")
                price = row.get("Value") / shares if shares and row.get("Value") else None
                total_value = row.get("Value")

                trades.append({
                    "ticker": ticker_sym,
                    "insider_name": str(row.get("Insider", ""))[:100],
                    "title": str(row.get("Position", ""))[:100],
                    "trade_type": _normalize_trade_type(str(row.get("Transaction", ""))),
                    "shares": int(shares) if shares else None,
                    "price": float(price) if price else None,
                    "total_value": float(total_value) if total_value else None,
                    "date": trade_date,
                })
            except Exception as e:
                logger.debug(f"Row parse error for {ticker_sym}: {e}")
    except Exception as e:
        logger.warning(f"Insider fetch failed for {ticker_sym}: {e}")
    return trades


def save_insider_transactions(trades: List[dict]):
    if not trades:
        return
    with get_db() as db:
        ticker_sym = trades[0]["ticker"]
        # Remove existing for this ticker to avoid duplicates
        db.query(InsiderTrade).filter(InsiderTrade.ticker == ticker_sym).delete()
        for t in trades:
            db.add(InsiderTrade(**t))
        db.commit()


def fetch_and_save_insider_data(tickers: List[str]):
    for i in range(0, len(tickers), BATCH_SIZE):
        batch = tickers[i: i + BATCH_SIZE]
        logger.info(f"Fetching insider data batch {i // BATCH_SIZE + 1}")
        for sym in batch:
            try:
                trades = fetch_insider_transactions(sym)
                save_insider_transactions(trades)
            except Exception as e:
                logger.warning(f"Insider save failed for {sym}: {e}")
        if i + BATCH_SIZE < len(tickers):
            time.sleep(BATCH_DELAY_SECONDS)


def get_insider_summary(ticker_sym: str, days: int = 90) -> dict:
    """
    Returns a summary dict for the insider scoring engine:
    net_buy_value, cluster_buying, ceo_cfo_buying, heavy_selling
    """
    cutoff = date.today() - timedelta(days=days)
    with get_db() as db:
        trades = db.query(InsiderTrade).filter(
            InsiderTrade.ticker == ticker_sym,
            InsiderTrade.date >= cutoff,
        ).all()

    if not trades:
        return {
            "net_buy_value": 0,
            "buy_count": 0,
            "sell_count": 0,
            "cluster_buying": False,
            "ceo_cfo_buying": False,
            "heavy_selling": False,
            "unique_buyers": 0,
        }

    buy_value = sum(t.total_value or 0 for t in trades if t.trade_type == "Buy")
    sell_value = sum(t.total_value or 0 for t in trades if t.trade_type == "Sell")
    buy_count = sum(1 for t in trades if t.trade_type == "Buy")
    sell_count = sum(1 for t in trades if t.trade_type == "Sell")
    unique_buyers = len({t.insider_name for t in trades if t.trade_type == "Buy"})

    ceo_cfo_buying = any(
        t.trade_type == "Buy" and t.title and any(
            role in t.title.upper() for role in ["CEO", "CFO", "CHIEF EXECUTIVE", "CHIEF FINANCIAL"]
        )
        for t in trades
    )

    heavy_selling = sell_value > buy_value * 5 and sell_count >= 3

    return {
        "net_buy_value": buy_value - sell_value,
        "buy_count": buy_count,
        "sell_count": sell_count,
        "cluster_buying": unique_buyers >= 3,
        "ceo_cfo_buying": ceo_cfo_buying,
        "heavy_selling": heavy_selling,
        "unique_buyers": unique_buyers,
    }
