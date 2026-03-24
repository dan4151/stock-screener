"""
Stock universe management — fetch S&P 600 / Russell 2000 constituents
and maintain the active ticker list.
"""
import logging
import time
from datetime import datetime
from typing import List

import yfinance as yf
import pandas as pd

from backend.config import MIN_MARKET_CAP, MAX_MARKET_CAP, BATCH_SIZE, BATCH_DELAY_SECONDS
from backend.database import get_db, Stock

logger = logging.getLogger(__name__)

# Curated seed list of small/mid cap US stocks used when index downloads fail.
# These span diverse sectors to give the screener real data to work with.
SEED_TICKERS = [
    # Industrials
    "LMB", "STRL", "DY", "AAON", "KTOS", "ASGN", "CSWI", "EXPO", "HEES", "MRC",
    # Technology
    "QLYS", "EVTC", "NCNO", "ALKT", "RPAY", "PAYO", "CWAN", "ACMR", "SITM", "FORM",
    # Healthcare
    "ACAD", "ITCI", "INVA", "HIMS", "NVCR", "PGNY", "PRVA", "AMED", "ENSG", "LHCG",
    # Consumer Discretionary
    "GSHD", "LESL", "XPOF", "DRVN", "PTVE", "BRZE", "YETI", "BOOT", "CAVA", "SHAK",
    # Financials
    "UFCS", "PLMR", "KFIN", "RYAN", "BWIN", "CTRE", "STRS", "ABCB", "HOMB", "TCBI",
    # Energy
    "CIVI", "MTDR", "SM", "CHRD", "DNOW", "PUMP", "PTEN", "NR", "WTTR", "KOS",
    # Materials
    "IOSP", "IPAR", "HCC", "AMR", "MTRN", "NVST", "KWR", "TROX", "SXT", "AVNT",
    # Real Estate
    "ILPT", "NXRT", "UE", "ELME", "GMRE", "PINE", "GOOD", "JBGS", "BRT", "ROCC",
    # Communication Services
    "LPSN", "AMCX", "TGNA", "GTN", "IHRT", "NWSA", "SBGI", "FUTU", "OPEN", "OPAD",
    # Utilities
    "SPWR", "RUN", "NOVA", "ARRY", "FSLR", "ENPH", "BE", "PLUG", "BLDP", "CLNE",
    # Additional high-quality small/mid caps
    "CELH", "PTON", "BYND", "RELY", "DLO", "RELY", "FLNC", "JOBY", "ACHR", "RKLB",
    "IONQ", "QUBT", "RGTI", "SOUN", "BBAI", "AIRS", "CFLT", "DDOG", "GTLB", "BILL",
    "PCVX", "RCKT", "VERA", "IMVT", "PRAX", "KRYS", "TARS", "CLDX", "IMCR", "DAWN",
    "OXM", "BKE", "PRGS", "MGRC", "GFF", "ASTE", "POWL", "KMPR", "SKYW", "SXI",
]
# Deduplicate
SEED_TICKERS = list(dict.fromkeys(SEED_TICKERS))


def fetch_universe_tickers() -> List[str]:
    """
    Try to download S&P 600 and Russell 2000 constituents via Wikipedia.
    Falls back to SEED_TICKERS on failure.
    """
    tickers = set()

    # S&P 600 from Wikipedia
    try:
        tables = pd.read_html(
            "https://en.wikipedia.org/wiki/List_of_S%26P_600_companies", timeout=15
        )
        for df in tables:
            for col in df.columns:
                col_str = str(col).lower()
                if "ticker" in col_str or "symbol" in col_str:
                    tickers.update(df[col].dropna().tolist())
                    break
        logger.info(f"Loaded {len(tickers)} tickers from S&P 600 Wikipedia")
    except Exception as e:
        logger.warning(f"Could not fetch S&P 600 from Wikipedia: {e}")

    if len(tickers) < 100:
        logger.info("Falling back to seed ticker list")
        tickers.update(SEED_TICKERS)

    return [str(t).strip().upper() for t in tickers if t and "." not in str(t)]


def sync_universe(tickers: List[str] = None):
    """
    Fetch metadata for each ticker and upsert into the stocks table.
    Filters to market cap range defined in config.
    """
    if tickers is None:
        tickers = fetch_universe_tickers()

    logger.info(f"Syncing universe for {len(tickers)} tickers")
    added = 0
    skipped = 0

    for i in range(0, len(tickers), BATCH_SIZE):
        batch = tickers[i: i + BATCH_SIZE]
        logger.info(f"Processing batch {i // BATCH_SIZE + 1}: {batch[:5]}...")

        for ticker_sym in batch:
            try:
                info = yf.Ticker(ticker_sym).info
                mc = info.get("marketCap") or 0
                if mc < MIN_MARKET_CAP or mc > MAX_MARKET_CAP:
                    skipped += 1
                    continue

                with get_db() as db:
                    existing = db.query(Stock).filter(Stock.ticker == ticker_sym).first()
                    if existing:
                        existing.market_cap = mc
                        existing.sector = info.get("sector")
                        existing.industry = info.get("industry")
                        existing.last_updated = datetime.utcnow()
                    else:
                        stock = Stock(
                            ticker=ticker_sym,
                            name=info.get("longName") or info.get("shortName") or ticker_sym,
                            sector=info.get("sector"),
                            industry=info.get("industry"),
                            market_cap=mc,
                            exchange=info.get("exchange"),
                            is_active=True,
                            last_updated=datetime.utcnow(),
                        )
                        db.add(stock)
                    db.commit()
                added += 1
            except Exception as e:
                logger.warning(f"Failed to fetch info for {ticker_sym}: {e}")
                skipped += 1

        if i + BATCH_SIZE < len(tickers):
            time.sleep(BATCH_DELAY_SECONDS)

    logger.info(f"Universe sync complete: {added} added/updated, {skipped} skipped")
    return added


def get_active_tickers(db) -> List[str]:
    rows = db.query(Stock.ticker).filter(Stock.is_active == True).all()
    return [r[0] for r in rows]
