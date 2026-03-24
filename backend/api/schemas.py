from datetime import date, datetime
from typing import List, Optional, Any
from pydantic import BaseModel


class SignalSchema(BaseModel):
    name: str
    value: Any
    label: str
    direction: str
    explanation: str


class StockSummary(BaseModel):
    ticker: str
    name: Optional[str]
    sector: Optional[str]
    industry: Optional[str]
    market_cap: Optional[float]
    current_price: Optional[float]
    composite_score: Optional[float]
    momentum_score: Optional[float]
    fundamental_score: Optional[float]
    insider_score: Optional[float]
    revision_score: Optional[float]
    risk_score: Optional[float]
    is_falling_knife: Optional[bool]
    ret_1m: Optional[float]
    pct_from_high: Optional[float]
    rsi: Optional[float]
    signal_count: Optional[int]
    risk_flag_count: Optional[int]
    last_updated: Optional[datetime]
    score_date: Optional[date]


class InsiderTradeSchema(BaseModel):
    id: int
    ticker: str
    insider_name: Optional[str]
    title: Optional[str]
    trade_type: str
    shares: Optional[int]
    price: Optional[float]
    total_value: Optional[float]
    date: date


class EarningsEstimateSchema(BaseModel):
    period: str
    consensus_eps: Optional[float]
    num_revisions_up: Optional[int]
    num_revisions_down: Optional[int]
    eps_estimate_30d_ago: Optional[float]
    eps_estimate_60d_ago: Optional[float]
    date: date


class PricePoint(BaseModel):
    date: str
    open: Optional[float]
    high: Optional[float]
    low: Optional[float]
    close: Optional[float]
    volume: Optional[int]


class StockDetail(BaseModel):
    ticker: str
    name: Optional[str]
    sector: Optional[str]
    industry: Optional[str]
    market_cap: Optional[float]
    exchange: Optional[str]
    current_price: Optional[float]
    ma50: Optional[float]
    ma200: Optional[float]
    rsi: Optional[float]
    high_52w: Optional[float]
    low_52w: Optional[float]
    pct_from_high: Optional[float]
    ret_1m: Optional[float]
    composite_score: Optional[float]
    momentum_score: Optional[float]
    fundamental_score: Optional[float]
    insider_score: Optional[float]
    revision_score: Optional[float]
    risk_score: Optional[float]
    signals: List[SignalSchema]
    risk_flags: List[str]
    insider_trades: List[InsiderTradeSchema]
    earnings_estimates: List[EarningsEstimateSchema]
    price_history: List[PricePoint]
    bull_case: List[str]
    bear_case: List[str]
    last_updated: Optional[datetime]


class ScreenerResponse(BaseModel):
    stocks: List[StockSummary]
    total: int
    average_score: Optional[float]
    last_refreshed: Optional[datetime]


class WatchlistItem(BaseModel):
    ticker: str
    added_date: date
    notes: Optional[str]
    entry_price: Optional[float]


class WatchlistAdd(BaseModel):
    ticker: str
    notes: Optional[str] = None
    entry_price: Optional[float] = None


class WatchlistUpdate(BaseModel):
    notes: Optional[str] = None
    entry_price: Optional[float] = None


class SectorSummary(BaseModel):
    sector: str
    stock_count: int
    avg_composite_score: Optional[float]
    avg_momentum_score: Optional[float]
    top_ticker: Optional[str]


class RefreshStatus(BaseModel):
    status: str
    message: str


class DataStatus(BaseModel):
    total_stocks: int
    stocks_with_scores: int
    last_price_update: Optional[datetime]
    last_fundamental_update: Optional[datetime]
    is_market_open: bool
    data_freshness: str  # "fresh", "stale", "very_stale"
