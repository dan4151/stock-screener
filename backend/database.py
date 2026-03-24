from sqlalchemy import (
    create_engine, Column, Text, Float, Integer, Boolean,
    DateTime, Date, ForeignKey, JSON
)
from sqlalchemy.orm import declarative_base, sessionmaker, Session
from sqlalchemy.sql import func
from contextlib import contextmanager
from backend.config import DATABASE_URL

engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False},
    echo=False,
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


class Stock(Base):
    __tablename__ = "stocks"
    ticker = Column(Text, primary_key=True)
    name = Column(Text, nullable=False)
    sector = Column(Text)
    industry = Column(Text)
    market_cap = Column(Float)
    exchange = Column(Text)
    is_active = Column(Boolean, default=True)
    last_updated = Column(DateTime, server_default=func.now())


class Price(Base):
    __tablename__ = "prices"
    ticker = Column(Text, ForeignKey("stocks.ticker"), primary_key=True)
    date = Column(Date, primary_key=True)
    open = Column(Float)
    high = Column(Float)
    low = Column(Float)
    close = Column(Float)
    adj_close = Column(Float)
    volume = Column(Integer)


class Fundamental(Base):
    __tablename__ = "fundamentals"
    ticker = Column(Text, ForeignKey("stocks.ticker"), primary_key=True)
    report_date = Column(Date, primary_key=True)
    revenue = Column(Float)
    net_income = Column(Float)
    eps = Column(Float)
    gross_margin = Column(Float)
    operating_margin = Column(Float)
    debt_to_equity = Column(Float)
    free_cash_flow = Column(Float)
    revenue_growth_yoy = Column(Float)
    eps_growth_yoy = Column(Float)


class EarningsEstimate(Base):
    __tablename__ = "earnings_estimates"
    ticker = Column(Text, ForeignKey("stocks.ticker"), primary_key=True)
    date = Column(Date, primary_key=True)
    period = Column(Text, primary_key=True)
    consensus_eps = Column(Float)
    num_revisions_up = Column(Integer)
    num_revisions_down = Column(Integer)
    eps_estimate_30d_ago = Column(Float)
    eps_estimate_60d_ago = Column(Float)


class InsiderTrade(Base):
    __tablename__ = "insider_trades"
    id = Column(Integer, primary_key=True, autoincrement=True)
    ticker = Column(Text, ForeignKey("stocks.ticker"))
    insider_name = Column(Text)
    title = Column(Text)
    trade_type = Column(Text, nullable=False)
    shares = Column(Integer)
    price = Column(Float)
    total_value = Column(Float)
    date = Column(Date, nullable=False)


class ScreenerScore(Base):
    __tablename__ = "screener_scores"
    ticker = Column(Text, ForeignKey("stocks.ticker"), primary_key=True)
    date = Column(Date, primary_key=True)
    composite_score = Column(Float)
    momentum_score = Column(Float)
    fundamental_score = Column(Float)
    insider_score = Column(Float)
    revision_score = Column(Float)
    risk_score = Column(Float)
    signals = Column(Text)    # JSON
    risk_flags = Column(Text) # JSON


class Watchlist(Base):
    __tablename__ = "watchlist"
    ticker = Column(Text, ForeignKey("stocks.ticker"), primary_key=True)
    added_date = Column(Date, nullable=False)
    notes = Column(Text)
    entry_price = Column(Float)


def init_db():
    Base.metadata.create_all(bind=engine)


@contextmanager
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def get_db_dependency():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
