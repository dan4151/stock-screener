"""
yfinance data fetcher — prices and fundamentals.
"""
import logging
import time
from datetime import date, datetime, timedelta
from typing import List, Optional

import yfinance as yf
import pandas as pd

from backend.config import BATCH_SIZE, BATCH_DELAY_SECONDS
from backend.database import get_db, Price, Fundamental, Stock

logger = logging.getLogger(__name__)


def fetch_price_history(ticker_sym: str, period: str = "2y") -> Optional[pd.DataFrame]:
    try:
        ticker = yf.Ticker(ticker_sym)
        hist = ticker.history(period=period)
        if hist.empty:
            return None
        hist.index = hist.index.tz_localize(None)
        return hist
    except Exception as e:
        logger.warning(f"Price fetch failed for {ticker_sym}: {e}")
        return None


def save_price_history(ticker_sym: str, hist: pd.DataFrame):
    with get_db() as db:
        for idx, row in hist.iterrows():
            price_date = idx.date() if hasattr(idx, "date") else idx
            existing = db.query(Price).filter(
                Price.ticker == ticker_sym,
                Price.date == price_date,
            ).first()
            if existing:
                continue
            p = Price(
                ticker=ticker_sym,
                date=price_date,
                open=row.get("Open"),
                high=row.get("High"),
                low=row.get("Low"),
                close=row.get("Close"),
                adj_close=row.get("Close"),
                volume=int(row.get("Volume", 0)),
            )
            db.add(p)
        db.commit()


def fetch_and_save_prices(tickers: List[str]):
    for i in range(0, len(tickers), BATCH_SIZE):
        batch = tickers[i: i + BATCH_SIZE]
        logger.info(f"Fetching prices batch {i // BATCH_SIZE + 1} ({len(batch)} tickers)")
        for sym in batch:
            try:
                hist = fetch_price_history(sym)
                if hist is not None:
                    save_price_history(sym, hist)
            except Exception as e:
                logger.warning(f"Price save failed for {sym}: {e}")
        if i + BATCH_SIZE < len(tickers):
            time.sleep(BATCH_DELAY_SECONDS)


def fetch_fundamentals(ticker_sym: str) -> Optional[dict]:
    try:
        info = yf.Ticker(ticker_sym).info
        return {
            "revenue": info.get("totalRevenue"),
            "net_income": info.get("netIncomeToCommon"),
            "eps": info.get("trailingEps"),
            "gross_margin": info.get("grossMargins"),
            "operating_margin": info.get("operatingMargins"),
            "debt_to_equity": info.get("debtToEquity"),
            "free_cash_flow": info.get("freeCashflow"),
            "market_cap": info.get("marketCap"),
            "fifty_day_avg": info.get("fiftyDayAverage"),
            "two_hundred_day_avg": info.get("twoHundredDayAverage"),
            "fifty_two_week_high": info.get("fiftyTwoWeekHigh"),
            "fifty_two_week_low": info.get("fiftyTwoWeekLow"),
            "short_percent": info.get("shortPercentOfFloat"),
            "forward_pe": info.get("forwardPE"),
            "trailing_pe": info.get("trailingPE"),
            "sector": info.get("sector"),
            "industry": info.get("industry"),
            "name": info.get("longName") or info.get("shortName"),
            "exchange": info.get("exchange"),
        }
    except Exception as e:
        logger.warning(f"Fundamentals fetch failed for {ticker_sym}: {e}")
        return None


def save_fundamentals(ticker_sym: str, data: dict):
    today = date.today()
    with get_db() as db:
        existing = db.query(Fundamental).filter(
            Fundamental.ticker == ticker_sym,
            Fundamental.report_date == today,
        ).first()

        # Attempt YoY revenue growth calculation from quarterly financials
        rev_growth = None
        eps_growth = None
        try:
            t = yf.Ticker(ticker_sym)
            fin = t.quarterly_financials
            if fin is not None and not fin.empty and "Total Revenue" in fin.index:
                rev_row = fin.loc["Total Revenue"].dropna()
                if len(rev_row) >= 5:
                    latest = rev_row.iloc[0]
                    year_ago = rev_row.iloc[4]
                    if year_ago and year_ago != 0:
                        rev_growth = (latest - year_ago) / abs(year_ago)
        except Exception:
            pass

        if existing:
            existing.revenue = data.get("revenue")
            existing.net_income = data.get("net_income")
            existing.eps = data.get("eps")
            existing.gross_margin = data.get("gross_margin")
            existing.operating_margin = data.get("operating_margin")
            existing.debt_to_equity = data.get("debt_to_equity")
            existing.free_cash_flow = data.get("free_cash_flow")
            existing.revenue_growth_yoy = rev_growth
            existing.eps_growth_yoy = eps_growth
        else:
            f = Fundamental(
                ticker=ticker_sym,
                report_date=today,
                revenue=data.get("revenue"),
                net_income=data.get("net_income"),
                eps=data.get("eps"),
                gross_margin=data.get("gross_margin"),
                operating_margin=data.get("operating_margin"),
                debt_to_equity=data.get("debt_to_equity"),
                free_cash_flow=data.get("free_cash_flow"),
                revenue_growth_yoy=rev_growth,
                eps_growth_yoy=eps_growth,
            )
            db.add(f)

        # Also update stock metadata
        stock = db.query(Stock).filter(Stock.ticker == ticker_sym).first()
        if stock:
            if data.get("market_cap"):
                stock.market_cap = data["market_cap"]
            if data.get("sector"):
                stock.sector = data["sector"]
            if data.get("industry"):
                stock.industry = data["industry"]
            stock.last_updated = datetime.utcnow()

        db.commit()


def fetch_and_save_fundamentals(tickers: List[str]):
    for i in range(0, len(tickers), BATCH_SIZE):
        batch = tickers[i: i + BATCH_SIZE]
        logger.info(f"Fetching fundamentals batch {i // BATCH_SIZE + 1}")
        for sym in batch:
            try:
                data = fetch_fundamentals(sym)
                if data:
                    save_fundamentals(sym, data)
            except Exception as e:
                logger.warning(f"Fundamentals save failed for {sym}: {e}")
        if i + BATCH_SIZE < len(tickers):
            time.sleep(BATCH_DELAY_SECONDS)


def get_recent_prices(ticker_sym: str, days: int = 252) -> Optional[pd.DataFrame]:
    """Retrieve recent prices from DB as a DataFrame."""
    cutoff = date.today() - timedelta(days=days)
    with get_db() as db:
        rows = db.query(Price).filter(
            Price.ticker == ticker_sym,
            Price.date >= cutoff,
        ).order_by(Price.date.asc()).all()

    if not rows:
        return None
    data = {
        "date": [r.date for r in rows],
        "open": [r.open for r in rows],
        "high": [r.high for r in rows],
        "low": [r.low for r in rows],
        "close": [r.close for r in rows],
        "adj_close": [r.adj_close for r in rows],
        "volume": [r.volume for r in rows],
    }
    df = pd.DataFrame(data)
    df["date"] = pd.to_datetime(df["date"])
    df = df.set_index("date")
    return df
