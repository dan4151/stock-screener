"""
FastAPI route handlers.
"""
import json
import logging
from datetime import date, datetime, timedelta
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks, Query
from sqlalchemy.orm import Session
from sqlalchemy import func, desc

from backend.database import (
    get_db_dependency, Stock, ScreenerScore, InsiderTrade,
    EarningsEstimate, Price, Watchlist, Fundamental,
)
from backend.api.schemas import (
    ScreenerResponse, StockSummary, StockDetail, SignalSchema,
    InsiderTradeSchema, EarningsEstimateSchema, PricePoint,
    WatchlistItem, WatchlistAdd, WatchlistUpdate,
    SectorSummary, RefreshStatus, DataStatus,
)
from backend.analysis.scorer import score_ticker, save_score
from backend.data.fetcher import fetch_price_history, save_price_history, fetch_fundamentals, save_fundamentals

router = APIRouter()
logger = logging.getLogger(__name__)


def _build_bull_bear(signals: List[dict], risk_flags: List[str]) -> tuple:
    bull = []
    bear = list(risk_flags[:5])  # first 5 risk flags as bear case

    for s in signals:
        if s["direction"] == "bullish":
            bull.append(s["explanation"])
        elif s["direction"] == "bearish":
            bear.append(s["explanation"])

    return bull[:6], bear[:6]


@router.get("/screener", response_model=ScreenerResponse)
def get_screener(
    min_score: float = Query(0, ge=0, le=100),
    min_market_cap: Optional[float] = None,
    max_market_cap: Optional[float] = None,
    sector: Optional[str] = None,
    exclude_sectors: Optional[str] = None,
    sort_by: str = "composite_score",
    order: str = "desc",
    limit: int = Query(100, le=500),
    hide_falling_knives: bool = False,
    insider_buying_only: bool = False,
    revisions_up_only: bool = False,
    db: Session = Depends(get_db_dependency),
):
    today = date.today()
    # Use most recent score date
    latest_date = db.query(func.max(ScreenerScore.date)).scalar()
    if not latest_date:
        return ScreenerResponse(stocks=[], total=0, average_score=None, last_refreshed=None)

    q = (
        db.query(ScreenerScore, Stock)
        .join(Stock, ScreenerScore.ticker == Stock.ticker)
        .filter(ScreenerScore.date == latest_date)
        .filter(ScreenerScore.composite_score >= min_score)
    )

    if min_market_cap:
        q = q.filter(Stock.market_cap >= min_market_cap)
    if max_market_cap:
        q = q.filter(Stock.market_cap <= max_market_cap)
    if sector:
        q = q.filter(Stock.sector == sector)
    if exclude_sectors:
        ex = [s.strip() for s in exclude_sectors.split(",")]
        q = q.filter(~Stock.sector.in_(ex))
    if insider_buying_only:
        q = q.filter(ScreenerScore.insider_score > 60)
    if revisions_up_only:
        q = q.filter(ScreenerScore.revision_score > 60)

    col_map = {
        "composite_score": ScreenerScore.composite_score,
        "momentum_score": ScreenerScore.momentum_score,
        "fundamental_score": ScreenerScore.fundamental_score,
        "revision_score": ScreenerScore.revision_score,
        "insider_score": ScreenerScore.insider_score,
        "market_cap": Stock.market_cap,
        "ticker": Stock.ticker,
    }
    sort_col = col_map.get(sort_by, ScreenerScore.composite_score)
    if order == "desc":
        q = q.order_by(desc(sort_col))
    else:
        q = q.order_by(sort_col)

    rows = q.limit(limit).all()

    last_refreshed = db.query(func.max(Stock.last_updated)).scalar()

    stocks = []
    for score_row, stock_row in rows:
        signals = json.loads(score_row.signals or "[]")
        risk_flags = json.loads(score_row.risk_flags or "[]")

        # Infer falling knife from risk flags
        is_knife = any("FALLING KNIFE" in f for f in risk_flags)
        if hide_falling_knives and is_knife:
            continue

        stocks.append(StockSummary(
            ticker=score_row.ticker,
            name=stock_row.name,
            sector=stock_row.sector,
            industry=stock_row.industry,
            market_cap=stock_row.market_cap,
            current_price=None,  # fetched lazily on detail page
            composite_score=score_row.composite_score,
            momentum_score=score_row.momentum_score,
            fundamental_score=score_row.fundamental_score,
            insider_score=score_row.insider_score,
            revision_score=score_row.revision_score,
            risk_score=score_row.risk_score,
            is_falling_knife=is_knife,
            ret_1m=None,
            pct_from_high=None,
            rsi=None,
            signal_count=len([s for s in signals if s.get("direction") == "bullish"]),
            risk_flag_count=len(risk_flags),
            last_updated=stock_row.last_updated,
            score_date=score_row.date,
        ))

    avg = sum(s.composite_score for s in stocks if s.composite_score) / len(stocks) if stocks else None
    return ScreenerResponse(
        stocks=stocks,
        total=len(stocks),
        average_score=round(avg, 1) if avg else None,
        last_refreshed=last_refreshed,
    )


@router.get("/stock/{ticker}", response_model=StockDetail)
def get_stock_detail(ticker: str, db: Session = Depends(get_db_dependency)):
    ticker = ticker.upper()
    stock = db.query(Stock).filter(Stock.ticker == ticker).first()
    if not stock:
        raise HTTPException(status_code=404, detail=f"Ticker {ticker} not found")

    latest_score = (
        db.query(ScreenerScore)
        .filter(ScreenerScore.ticker == ticker)
        .order_by(desc(ScreenerScore.date))
        .first()
    )

    # Price history (1 year)
    cutoff = date.today() - timedelta(days=365)
    price_rows = (
        db.query(Price)
        .filter(Price.ticker == ticker, Price.date >= cutoff)
        .order_by(Price.date.asc())
        .all()
    )

    price_history = [
        PricePoint(
            date=str(p.date),
            open=p.open, high=p.high, low=p.low, close=p.close, volume=p.volume,
        )
        for p in price_rows
    ]

    # Current price from last price entry
    current_price = price_rows[-1].close if price_rows else None

    # Insider trades (6 months)
    six_months_ago = date.today() - timedelta(days=180)
    insider_rows = (
        db.query(InsiderTrade)
        .filter(InsiderTrade.ticker == ticker, InsiderTrade.date >= six_months_ago)
        .order_by(desc(InsiderTrade.date))
        .limit(20)
        .all()
    )
    insider_trades = [
        InsiderTradeSchema(
            id=r.id, ticker=r.ticker, insider_name=r.insider_name, title=r.title,
            trade_type=r.trade_type, shares=r.shares, price=r.price,
            total_value=r.total_value, date=r.date,
        )
        for r in insider_rows
    ]

    # Earnings estimates
    ee_rows = (
        db.query(EarningsEstimate)
        .filter(EarningsEstimate.ticker == ticker)
        .order_by(desc(EarningsEstimate.date))
        .limit(12)
        .all()
    )
    estimates = [
        EarningsEstimateSchema(
            period=r.period,
            consensus_eps=r.consensus_eps,
            num_revisions_up=r.num_revisions_up,
            num_revisions_down=r.num_revisions_down,
            eps_estimate_30d_ago=r.eps_estimate_30d_ago,
            eps_estimate_60d_ago=r.eps_estimate_60d_ago,
            date=r.date,
        )
        for r in ee_rows
    ]

    signals = []
    risk_flags = []
    bull_case = []
    bear_case = []
    ma50 = ma200 = rsi = high_52w = low_52w = pct_from_high = ret_1m = None
    composite = momentum = fundamental = insider = revision = risk_s = None

    if latest_score:
        raw_signals = json.loads(latest_score.signals or "[]")
        risk_flags = json.loads(latest_score.risk_flags or "[]")
        signals = [SignalSchema(**s) for s in raw_signals]
        bull_case, bear_case = _build_bull_bear(raw_signals, risk_flags)
        composite = latest_score.composite_score
        momentum = latest_score.momentum_score
        fundamental = latest_score.fundamental_score
        insider = latest_score.insider_score
        revision = latest_score.revision_score
        risk_s = latest_score.risk_score

    # Compute MAs from price history if available
    if len(price_rows) >= 50:
        closes = [p.close for p in price_rows if p.close]
        if len(closes) >= 50:
            ma50 = sum(closes[-50:]) / 50
        if len(closes) >= 200:
            ma200 = sum(closes[-200:]) / 200
        if closes:
            high_52w = max(closes[-252:]) if len(closes) >= 252 else max(closes)
            low_52w = min(closes[-252:]) if len(closes) >= 252 else min(closes)
            if high_52w and current_price:
                pct_from_high = (current_price - high_52w) / high_52w
            if len(closes) >= 21:
                ret_1m = (closes[-1] / closes[-21] - 1)

    return StockDetail(
        ticker=ticker,
        name=stock.name,
        sector=stock.sector,
        industry=stock.industry,
        market_cap=stock.market_cap,
        exchange=stock.exchange,
        current_price=current_price,
        ma50=ma50,
        ma200=ma200,
        rsi=rsi,
        high_52w=high_52w,
        low_52w=low_52w,
        pct_from_high=pct_from_high,
        ret_1m=ret_1m,
        composite_score=composite,
        momentum_score=momentum,
        fundamental_score=fundamental,
        insider_score=insider,
        revision_score=revision,
        risk_score=risk_s,
        signals=signals,
        risk_flags=risk_flags,
        insider_trades=insider_trades,
        earnings_estimates=estimates,
        price_history=price_history,
        bull_case=bull_case,
        bear_case=bear_case,
        last_updated=stock.last_updated,
    )


@router.get("/stock/{ticker}/signals")
def get_stock_signals(ticker: str, db: Session = Depends(get_db_dependency)):
    ticker = ticker.upper()
    score = (
        db.query(ScreenerScore)
        .filter(ScreenerScore.ticker == ticker)
        .order_by(desc(ScreenerScore.date))
        .first()
    )
    if not score:
        raise HTTPException(status_code=404, detail="No score data for ticker")
    return {
        "ticker": ticker,
        "signals": json.loads(score.signals or "[]"),
        "risk_flags": json.loads(score.risk_flags or "[]"),
    }


@router.get("/sectors", response_model=List[SectorSummary])
def get_sectors(db: Session = Depends(get_db_dependency)):
    latest_date = db.query(func.max(ScreenerScore.date)).scalar()
    if not latest_date:
        return []

    rows = (
        db.query(
            Stock.sector,
            func.count(Stock.ticker).label("stock_count"),
            func.avg(ScreenerScore.composite_score).label("avg_composite"),
            func.avg(ScreenerScore.momentum_score).label("avg_momentum"),
        )
        .join(ScreenerScore, Stock.ticker == ScreenerScore.ticker)
        .filter(ScreenerScore.date == latest_date)
        .filter(Stock.sector != None)
        .group_by(Stock.sector)
        .order_by(desc("avg_composite"))
        .all()
    )

    results = []
    for row in rows:
        # Find top ticker in sector
        top = (
            db.query(ScreenerScore.ticker)
            .join(Stock, ScreenerScore.ticker == Stock.ticker)
            .filter(ScreenerScore.date == latest_date, Stock.sector == row.sector)
            .order_by(desc(ScreenerScore.composite_score))
            .first()
        )
        results.append(SectorSummary(
            sector=row.sector or "Unknown",
            stock_count=row.stock_count,
            avg_composite_score=round(row.avg_composite, 1) if row.avg_composite else None,
            avg_momentum_score=round(row.avg_momentum, 1) if row.avg_momentum else None,
            top_ticker=top[0] if top else None,
        ))
    return results


@router.get("/watchlist", response_model=List[WatchlistItem])
def get_watchlist(db: Session = Depends(get_db_dependency)):
    rows = db.query(Watchlist).all()
    return [WatchlistItem(
        ticker=r.ticker, added_date=r.added_date, notes=r.notes, entry_price=r.entry_price
    ) for r in rows]


@router.post("/watchlist", response_model=WatchlistItem)
def add_to_watchlist(item: WatchlistAdd, db: Session = Depends(get_db_dependency)):
    ticker = item.ticker.upper()
    existing = db.query(Watchlist).filter(Watchlist.ticker == ticker).first()
    if existing:
        raise HTTPException(status_code=400, detail="Already in watchlist")

    # Get current price for entry
    entry_price = item.entry_price
    if not entry_price:
        last_price = (
            db.query(Price)
            .filter(Price.ticker == ticker)
            .order_by(desc(Price.date))
            .first()
        )
        if last_price:
            entry_price = last_price.close

    w = Watchlist(
        ticker=ticker,
        added_date=date.today(),
        notes=item.notes,
        entry_price=entry_price,
    )
    db.add(w)
    db.commit()
    return WatchlistItem(ticker=w.ticker, added_date=w.added_date, notes=w.notes, entry_price=w.entry_price)


@router.patch("/watchlist/{ticker}", response_model=WatchlistItem)
def update_watchlist_item(ticker: str, update: WatchlistUpdate, db: Session = Depends(get_db_dependency)):
    ticker = ticker.upper()
    w = db.query(Watchlist).filter(Watchlist.ticker == ticker).first()
    if not w:
        raise HTTPException(status_code=404, detail="Not in watchlist")
    if update.notes is not None:
        w.notes = update.notes
    if update.entry_price is not None:
        w.entry_price = update.entry_price
    db.commit()
    return WatchlistItem(ticker=w.ticker, added_date=w.added_date, notes=w.notes, entry_price=w.entry_price)


@router.delete("/watchlist/{ticker}")
def remove_from_watchlist(ticker: str, db: Session = Depends(get_db_dependency)):
    ticker = ticker.upper()
    w = db.query(Watchlist).filter(Watchlist.ticker == ticker).first()
    if not w:
        raise HTTPException(status_code=404, detail="Not in watchlist")
    db.delete(w)
    db.commit()
    return {"status": "removed", "ticker": ticker}


@router.post("/refresh", response_model=RefreshStatus)
def trigger_refresh(background_tasks: BackgroundTasks, db: Session = Depends(get_db_dependency)):
    from backend.data.universe import get_active_tickers

    def _do_refresh():
        from backend.data.fetcher import fetch_and_save_prices, fetch_and_save_fundamentals
        from backend.data.insider import fetch_and_save_insider_data
        from backend.data.earnings import fetch_and_save_earnings
        from backend.analysis.scorer import score_all_tickers

        with __import__("backend.database", fromlist=["get_db"]).get_db() as _db:
            tickers = get_active_tickers(_db)

        logger.info(f"Background refresh for {len(tickers)} tickers")
        fetch_and_save_prices(tickers)
        fetch_and_save_fundamentals(tickers)
        fetch_and_save_insider_data(tickers)
        fetch_and_save_earnings(tickers)
        score_all_tickers(tickers)
        logger.info("Background refresh complete")

    background_tasks.add_task(_do_refresh)
    return RefreshStatus(status="started", message="Data refresh triggered in background")


@router.get("/status", response_model=DataStatus)
def get_status(db: Session = Depends(get_db_dependency)):
    total_stocks = db.query(func.count(Stock.ticker)).filter(Stock.is_active == True).scalar() or 0
    stocks_with_scores = db.query(func.count(ScreenerScore.ticker.distinct())).scalar() or 0
    last_price = db.query(func.max(Price.date)).scalar()
    last_fund = db.query(func.max(Stock.last_updated)).scalar()

    # Data freshness
    if last_price:
        days_old = (date.today() - last_price).days
        if days_old <= 1:
            freshness = "fresh"
        elif days_old <= 5:
            freshness = "stale"
        else:
            freshness = "very_stale"
    else:
        freshness = "no_data"

    # Simple market hours check (ET)
    now = datetime.utcnow()
    market_open = (
        now.weekday() < 5 and
        (now.hour, now.minute) >= (13, 30) and
        (now.hour, now.minute) < (20, 0)
    )

    return DataStatus(
        total_stocks=total_stocks,
        stocks_with_scores=stocks_with_scores,
        last_price_update=datetime.combine(last_price, datetime.min.time()) if last_price else None,
        last_fundamental_update=last_fund,
        is_market_open=market_open,
        data_freshness=freshness,
    )
