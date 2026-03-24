"""
Momentum / price trend screener.
Avoids falling knives; finds stocks that are bottoming or turning up.
"""
import logging
from typing import Optional

import numpy as np
import pandas as pd

from backend.screeners.base import BaseScreener, ScreenerResult, SignalResult
from backend.data.fetcher import get_recent_prices

logger = logging.getLogger(__name__)


def compute_rsi(prices: pd.Series, period: int = 14) -> float:
    delta = prices.diff()
    gain = delta.clip(lower=0).rolling(period).mean()
    loss = (-delta.clip(upper=0)).rolling(period).mean()
    rs = gain / loss.replace(0, np.nan)
    rsi = 100 - (100 / (1 + rs))
    return float(rsi.iloc[-1]) if not rsi.empty else 50.0


class MomentumScreener(BaseScreener):
    name = "momentum"

    def score(self, ticker: str, prices_df: pd.DataFrame = None, **kwargs) -> ScreenerResult:
        result = ScreenerResult(ticker=ticker)

        if prices_df is None:
            prices_df = get_recent_prices(ticker, days=300)

        if prices_df is None or len(prices_df) < 50:
            result.score = 50.0
            result.signals.append(SignalResult(
                name="insufficient_data", value=0, label="No price data",
                direction="neutral", explanation="Not enough price history to calculate momentum."
            ))
            return result

        close = prices_df["close"].dropna()
        volume = prices_df["volume"].dropna()

        current_price = float(close.iloc[-1])
        ma50 = float(close.rolling(50).mean().iloc[-1]) if len(close) >= 50 else None
        ma200 = float(close.rolling(200).mean().iloc[-1]) if len(close) >= 200 else None
        rsi = compute_rsi(close)

        high_52w = float(close.tail(252).max())
        low_52w = float(close.tail(252).min())
        pct_from_high = (current_price - high_52w) / high_52w if high_52w else 0
        ret_1m = float((close.iloc[-1] / close.iloc[-21] - 1) if len(close) >= 21 else 0)
        ret_3m = float((close.iloc[-1] / close.iloc[-63] - 1) if len(close) >= 63 else 0)

        score = 0.0
        signals = []

        # Above 50-day MA (+20)
        if ma50 and current_price > ma50:
            score += 20
            signals.append(SignalResult(
                name="above_50ma", value=round(pct_from_high * 100, 1),
                label="Above 50-day MA",
                direction="bullish",
                explanation=f"Price ${current_price:.2f} is above its 50-day moving average (${ma50:.2f}), showing short-term strength.",
            ))
        elif ma50:
            pct_below = (ma50 - current_price) / ma50 * 100
            signals.append(SignalResult(
                name="below_50ma", value=round(pct_below, 1),
                label="Below 50-day MA",
                direction="bearish",
                explanation=f"Price is {pct_below:.1f}% below its 50-day moving average — short-term trend is down.",
            ))

        # Above 200-day MA (+15)
        if ma200:
            if current_price > ma200:
                score += 15
                signals.append(SignalResult(
                    name="above_200ma", value=round((current_price / ma200 - 1) * 100, 1),
                    label="Above 200-day MA",
                    direction="bullish",
                    explanation=f"Price is above the 200-day MA (${ma200:.2f}) — long-term trend intact.",
                ))
            else:
                pct_below = (ma200 - current_price) / ma200 * 100
                signals.append(SignalResult(
                    name="below_200ma", value=round(pct_below, 1),
                    label="Below 200-day MA",
                    direction="bearish",
                    explanation=f"Price is {pct_below:.1f}% below the 200-day MA — long-term trend is broken.",
                ))

        # Golden cross (+15)
        if ma50 and ma200:
            if ma50 > ma200:
                score += 15
                signals.append(SignalResult(
                    name="golden_cross", value=round((ma50 / ma200 - 1) * 100, 1),
                    label="Golden Cross (50MA > 200MA)",
                    direction="bullish",
                    explanation="The 50-day MA is above the 200-day MA — a classically bullish configuration.",
                ))
            else:
                signals.append(SignalResult(
                    name="death_cross", value=round((ma200 / ma50 - 1) * 100, 1),
                    label="Death Cross (50MA < 200MA)",
                    direction="bearish",
                    explanation="The 50-day MA has crossed below the 200-day MA — a classically bearish signal.",
                ))

        # RSI sweet spot 40-65 (+10)
        if 40 <= rsi <= 65:
            score += 10
            signals.append(SignalResult(
                name="rsi_healthy", value=round(rsi, 1),
                label=f"RSI {rsi:.0f} (Healthy Range)",
                direction="bullish",
                explanation=f"RSI of {rsi:.0f} is in the sweet spot (40-65) — not overbought, not oversold.",
            ))
        elif rsi > 70:
            signals.append(SignalResult(
                name="rsi_overbought", value=round(rsi, 1),
                label=f"RSI {rsi:.0f} (Overbought)",
                direction="bearish",
                explanation=f"RSI of {rsi:.0f} suggests the stock may be overbought short-term.",
            ))
        elif rsi < 30:
            signals.append(SignalResult(
                name="rsi_oversold", value=round(rsi, 1),
                label=f"RSI {rsi:.0f} (Oversold)",
                direction="neutral",
                explanation=f"RSI of {rsi:.0f} is oversold — could bounce, but could also keep falling.",
            ))

        # Within 20% of 52-week high (+15)
        if pct_from_high >= -0.20:
            score += 15
            signals.append(SignalResult(
                name="near_52w_high", value=round(pct_from_high * 100, 1),
                label=f"{abs(pct_from_high)*100:.0f}% from 52-week high",
                direction="bullish",
                explanation=f"Within 20% of the 52-week high — strength, not a falling knife.",
            ))
        else:
            signals.append(SignalResult(
                name="far_from_52w_high", value=round(pct_from_high * 100, 1),
                label=f"{abs(pct_from_high)*100:.0f}% below 52-week high",
                direction="bearish" if pct_from_high < -0.40 else "neutral",
                explanation=f"Down {abs(pct_from_high)*100:.0f}% from its 52-week high.",
            ))

        # Positive 1-month return (+10)
        if ret_1m > 0:
            score += 10
            signals.append(SignalResult(
                name="positive_1m", value=round(ret_1m * 100, 1),
                label=f"+{ret_1m*100:.1f}% last 30 days",
                direction="bullish",
                explanation=f"Up {ret_1m*100:.1f}% over the past month — recent positive momentum.",
            ))
        elif ret_1m < -0.10:
            signals.append(SignalResult(
                name="negative_1m", value=round(ret_1m * 100, 1),
                label=f"{ret_1m*100:.1f}% last 30 days",
                direction="bearish",
                explanation=f"Down {abs(ret_1m)*100:.1f}% over the past month.",
            ))

        # Volume increasing on up days (+15)
        if len(close) >= 21 and len(volume) >= 21:
            recent = prices_df.tail(21).copy()
            recent["up_day"] = recent["close"].diff() > 0
            up_vol = recent.loc[recent["up_day"], "volume"].mean()
            down_vol = recent.loc[~recent["up_day"], "volume"].mean()
            if up_vol and down_vol and up_vol > down_vol * 1.1:
                score += 15
                signals.append(SignalResult(
                    name="volume_on_up_days", value=round(up_vol / down_vol, 2),
                    label="Higher volume on up days",
                    direction="bullish",
                    explanation=f"Volume on up days is {up_vol/down_vol:.1f}x higher than on down days — institutional accumulation signal.",
                ))

        result.score = self.clamp(score)
        result.signals = signals
        result.raw_data = {
            "current_price": current_price,
            "ma50": ma50,
            "ma200": ma200,
            "rsi": rsi,
            "high_52w": high_52w,
            "low_52w": low_52w,
            "pct_from_high": pct_from_high,
            "ret_1m": ret_1m,
            "ret_3m": ret_3m,
        }
        return result
