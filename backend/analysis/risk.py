"""
Risk flag identifier.
Checks for dilution, short interest, analyst downgrades, etc.
"""
import logging
from datetime import date, timedelta
from typing import List, Tuple

import yfinance as yf

from backend.database import get_db, Fundamental, InsiderTrade

logger = logging.getLogger(__name__)


def identify_risk_flags(ticker: str, market_cap: float = None, momentum_data: dict = None) -> Tuple[float, List[str]]:
    """
    Returns (risk_score 0-100, list_of_risk_flag_strings).
    Higher score = MORE risk.
    """
    risk_score = 0.0
    flags = []

    # 1. Market cap < $300M — liquidity warning
    if market_cap and market_cap < 300_000_000:
        risk_score += 10
        flags.append(f"LIQUIDITY WARNING: Market cap ${market_cap/1e6:.0f}M is below $300M threshold.")

    # 2. Short interest > 15%
    try:
        info = yf.Ticker(ticker).info
        short_pct = info.get("shortPercentOfFloat")
        if short_pct and short_pct > 0.15:
            risk_score += 15
            flags.append(f"HIGH SHORT INTEREST: {short_pct*100:.1f}% of float is sold short — high squeeze risk both ways.")

        # 3. No analyst coverage
        num_analysts = info.get("numberOfAnalystOpinions") or 0
        if num_analysts == 0:
            risk_score += 10
            flags.append("NO ANALYST COVERAGE: No analyst coverage found — limited institutional visibility.")
        elif num_analysts < 3:
            risk_score += 5
            flags.append(f"LIMITED COVERAGE: Only {num_analysts} analyst(s) cover this stock.")

    except Exception as e:
        logger.debug(f"Risk info fetch failed for {ticker}: {e}")

    # 4. Falling knife detection from momentum data
    if momentum_data:
        pct_from_high = momentum_data.get("pct_from_high", 0)
        if pct_from_high < -0.40:
            risk_score += 20
            flags.append(f"DEEP DRAWDOWN: Down {abs(pct_from_high)*100:.0f}% from 52-week high — severe downtrend risk.")

    # 5. High debt from fundamentals
    with get_db() as db:
        fund = db.query(Fundamental).filter(
            Fundamental.ticker == ticker
        ).order_by(Fundamental.report_date.desc()).first()

    if fund:
        if fund.debt_to_equity and fund.debt_to_equity > 200:
            risk_score += 15
            flags.append(f"HIGH LEVERAGE: Debt-to-equity of {fund.debt_to_equity/100:.1f}x — significant financial risk if business slows.")
        if fund.free_cash_flow and fund.free_cash_flow < 0:
            burn = abs(fund.free_cash_flow)
            risk_score += 10
            flags.append(f"CASH BURN: Burning ${burn/1e6:.0f}M/quarter in free cash flow — dependent on external financing.")
        if fund.revenue_growth_yoy is not None and fund.revenue_growth_yoy < -0.10:
            risk_score += 15
            flags.append(f"REVENUE DECLINE: Revenue down {abs(fund.revenue_growth_yoy)*100:.0f}% YoY — fundamental deterioration.")

    return min(risk_score, 100.0), flags
