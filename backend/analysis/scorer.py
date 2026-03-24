"""
Composite scoring engine.
Combines momentum, fundamental, revision, insider, and risk scores.
"""
import json
import logging
from datetime import date
from typing import Optional

from backend.config import WEIGHTS
from backend.screeners.momentum import MomentumScreener
from backend.screeners.fundamental import FundamentalScreener
from backend.screeners.insider_signal import InsiderScreener
from backend.screeners.composite import RevisionScreener
from backend.screeners.falling_knife import detect_falling_knife
from backend.analysis.risk import identify_risk_flags
from backend.database import get_db, ScreenerScore, Stock
from backend.data.fetcher import get_recent_prices

logger = logging.getLogger(__name__)

_momentum_screener = MomentumScreener()
_fundamental_screener = FundamentalScreener()
_insider_screener = InsiderScreener()
_revision_screener = RevisionScreener()


def score_ticker(ticker: str) -> Optional[dict]:
    """
    Compute full composite score for a single ticker.
    Returns dict with all sub-scores, signals, and flags.
    """
    try:
        prices_df = get_recent_prices(ticker, days=300)
        momentum_result = _momentum_screener.score(ticker, prices_df=prices_df)
        fundamental_result = _fundamental_screener.score(ticker)
        insider_result = _insider_screener.score(ticker)
        revision_result = _revision_screener.score(ticker)

        # Get market cap for risk assessment
        with get_db() as db:
            stock = db.query(Stock).filter(Stock.ticker == ticker).first()
            market_cap = stock.market_cap if stock else None

        risk_score, risk_flags = identify_risk_flags(
            ticker,
            market_cap=market_cap,
            momentum_data=momentum_result.raw_data,
        )

        # Falling knife check
        is_knife, knife_reasons = detect_falling_knife(ticker, prices_df=prices_df)
        if is_knife:
            for reason in knife_reasons:
                risk_flags.append(f"FALLING KNIFE: {reason}")
            # Add knife reasons as risk flags
            risk_score = min(risk_score + 30, 100)

        # Composite calculation
        composite = (
            revision_result.score * WEIGHTS["revision"] +
            fundamental_result.score * WEIGHTS["fundamental"] +
            momentum_result.score * WEIGHTS["momentum"] +
            insider_result.score * WEIGHTS["insider"] +
            (100 - risk_score) * WEIGHTS["risk"]
        )

        # Hard cap for falling knives
        if is_knife:
            composite = min(composite, 40.0)

        # Bonus: cluster buying AND revisions up
        rev_raw = revision_result.raw_data
        insider_raw = insider_result.raw_data
        if insider_raw.get("cluster_buying") and rev_raw.get("total_ups", 0) > rev_raw.get("total_downs", 0):
            composite = min(composite + 10, 100)

        # Cap if margin compressing AND revenue decelerating
        fund_raw = fundamental_result.raw_data
        margin_compressing = any(
            s.name == "margin_compression" for s in fundamental_result.signals
        )
        rev_decelerating = (
            fund_raw.get("revenue_growth_yoy") is not None and
            fund_raw.get("revenue_growth_yoy", 0) < 0
        )
        if margin_compressing and rev_decelerating:
            composite = min(composite, 50.0)

        composite = max(0.0, min(100.0, composite))

        # Collect all signals
        all_signals = (
            revision_result.signals +
            fundamental_result.signals +
            momentum_result.signals +
            insider_result.signals
        )
        signals_json = json.dumps([
            {
                "name": s.name,
                "value": s.value,
                "label": s.label,
                "direction": s.direction,
                "explanation": s.explanation,
            }
            for s in all_signals
        ])

        return {
            "ticker": ticker,
            "date": date.today(),
            "composite_score": round(composite, 1),
            "momentum_score": round(momentum_result.score, 1),
            "fundamental_score": round(fundamental_result.score, 1),
            "insider_score": round(insider_result.score, 1),
            "revision_score": round(revision_result.score, 1),
            "risk_score": round(risk_score, 1),
            "signals": signals_json,
            "risk_flags": json.dumps(risk_flags),
            "is_falling_knife": is_knife,
            "current_price": momentum_result.raw_data.get("current_price"),
            "ma50": momentum_result.raw_data.get("ma50"),
            "ma200": momentum_result.raw_data.get("ma200"),
            "rsi": momentum_result.raw_data.get("rsi"),
            "pct_from_high": momentum_result.raw_data.get("pct_from_high"),
            "ret_1m": momentum_result.raw_data.get("ret_1m"),
        }
    except Exception as e:
        logger.error(f"Score failed for {ticker}: {e}", exc_info=True)
        return None


def save_score(score_data: dict):
    with get_db() as db:
        existing = db.query(ScreenerScore).filter(
            ScreenerScore.ticker == score_data["ticker"],
            ScreenerScore.date == score_data["date"],
        ).first()
        if existing:
            existing.composite_score = score_data["composite_score"]
            existing.momentum_score = score_data["momentum_score"]
            existing.fundamental_score = score_data["fundamental_score"]
            existing.insider_score = score_data["insider_score"]
            existing.revision_score = score_data["revision_score"]
            existing.risk_score = score_data["risk_score"]
            existing.signals = score_data["signals"]
            existing.risk_flags = score_data["risk_flags"]
        else:
            row = ScreenerScore(
                ticker=score_data["ticker"],
                date=score_data["date"],
                composite_score=score_data["composite_score"],
                momentum_score=score_data["momentum_score"],
                fundamental_score=score_data["fundamental_score"],
                insider_score=score_data["insider_score"],
                revision_score=score_data["revision_score"],
                risk_score=score_data["risk_score"],
                signals=score_data["signals"],
                risk_flags=score_data["risk_flags"],
            )
            db.add(row)
        db.commit()


def score_all_tickers(tickers: list):
    logger.info(f"Scoring {len(tickers)} tickers")
    for i, ticker in enumerate(tickers):
        try:
            data = score_ticker(ticker)
            if data:
                save_score(data)
            if (i + 1) % 50 == 0:
                logger.info(f"Scored {i + 1}/{len(tickers)}")
        except Exception as e:
            logger.warning(f"Scoring failed for {ticker}: {e}")
    logger.info("Scoring complete")
