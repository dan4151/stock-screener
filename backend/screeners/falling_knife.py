"""
Falling knife detector.
Returns True if the stock is in a broken trend and should be flagged.
"""
import logging
from typing import Tuple, List

import pandas as pd

from backend.data.fetcher import get_recent_prices

logger = logging.getLogger(__name__)


def detect_falling_knife(ticker: str, prices_df: pd.DataFrame = None) -> Tuple[bool, List[str]]:
    """
    Returns (is_falling_knife, list_of_reasons).
    """
    if prices_df is None:
        prices_df = get_recent_prices(ticker, days=300)

    if prices_df is None or len(prices_df) < 50:
        return False, []

    close = prices_df["close"].dropna()
    volume = prices_df["volume"].dropna()
    current_price = float(close.iloc[-1])

    ma50 = float(close.rolling(50).mean().iloc[-1]) if len(close) >= 50 else None
    ma200 = float(close.rolling(200).mean().iloc[-1]) if len(close) >= 200 else None
    high_52w = float(close.tail(252).max())
    pct_from_high = (current_price - high_52w) / high_52w if high_52w else 0

    # Recent lows: is price making new 20-day lows?
    low_20d = float(close.tail(20).min())
    making_new_lows = current_price <= low_20d * 1.02  # within 2% of 20-day low

    # Volume declining
    recent_vol = float(volume.tail(20).mean()) if len(volume) >= 20 else None
    older_vol = float(volume.iloc[-60:-20].mean()) if len(volume) >= 60 else None
    volume_declining = recent_vol and older_vol and recent_vol < older_vol * 0.85

    reasons = []
    is_knife = False

    # Condition 1: Below both MAs AND making new lows
    if ma50 and ma200 and current_price < ma50 and current_price < ma200 and making_new_lows:
        is_knife = True
        reasons.append(f"Price is below both 50-day (${ma50:.2f}) and 200-day (${ma200:.2f}) moving averages and making new lows.")

    # Condition 2: Down >30% from 52-week high with no bounce (still within 5% of recent lows)
    if pct_from_high < -0.30:
        ret_1m = float((close.iloc[-1] / close.iloc[-21] - 1)) if len(close) >= 21 else 0
        if ret_1m < -0.05:
            is_knife = True
            reasons.append(f"Down {abs(pct_from_high)*100:.0f}% from 52-week high with no meaningful bounce ({ret_1m*100:.1f}% last 30 days).")

    # Condition 3: Below 200-day MA with declining volume (distribution, not accumulation)
    if ma200 and current_price < ma200 and volume_declining:
        is_knife = True
        reasons.append(f"Trading below 200-day MA with declining volume — no signs of accumulation.")

    return is_knife, reasons
