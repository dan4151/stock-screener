"""
Fundamental screener — earnings, margins, growth.
"""
import logging
from datetime import date
from typing import Optional

from backend.screeners.base import BaseScreener, ScreenerResult, SignalResult
from backend.database import get_db, Fundamental

logger = logging.getLogger(__name__)


class FundamentalScreener(BaseScreener):
    name = "fundamental"

    def score(self, ticker: str, **kwargs) -> ScreenerResult:
        result = ScreenerResult(ticker=ticker)

        # Get latest two fundamental snapshots for trend comparison
        with get_db() as db:
            rows = db.query(Fundamental).filter(
                Fundamental.ticker == ticker
            ).order_by(Fundamental.report_date.desc()).limit(2).all()

        if not rows:
            result.score = 50.0  # neutral — no data
            result.signals.append(SignalResult(
                name="no_fundamental_data", value=0,
                label="No fundamental data",
                direction="neutral",
                explanation="No fundamental data available yet — score is neutral.",
            ))
            return result

        latest = rows[0]
        prior = rows[1] if len(rows) > 1 else None

        score = 50.0  # start neutral
        signals = []

        # Revenue growth YoY
        rev_growth = latest.revenue_growth_yoy
        if rev_growth is not None:
            if rev_growth >= 0.40:
                score += 20
                signals.append(SignalResult(
                    name="strong_rev_growth", value=round(rev_growth * 100, 1),
                    label=f"Revenue +{rev_growth*100:.0f}% YoY",
                    direction="bullish",
                    explanation=f"Revenue is growing {rev_growth*100:.0f}% year-over-year — strong top-line momentum.",
                ))
            elif rev_growth >= 0.10:
                score += 10
                signals.append(SignalResult(
                    name="rev_growth", value=round(rev_growth * 100, 1),
                    label=f"Revenue +{rev_growth*100:.0f}% YoY",
                    direction="bullish",
                    explanation=f"Revenue growing {rev_growth*100:.0f}% YoY — healthy top-line growth.",
                ))
            elif rev_growth < 0:
                score -= 15
                signals.append(SignalResult(
                    name="rev_decline", value=round(rev_growth * 100, 1),
                    label=f"Revenue {rev_growth*100:.0f}% YoY",
                    direction="bearish",
                    explanation=f"Revenue is declining {abs(rev_growth)*100:.0f}% — the top line is shrinking.",
                ))

        # Operating margin
        op_margin = latest.operating_margin
        if op_margin is not None:
            if op_margin > 0.15:
                score += 10
                signals.append(SignalResult(
                    name="strong_margins", value=round(op_margin * 100, 1),
                    label=f"Operating Margin {op_margin*100:.0f}%",
                    direction="bullish",
                    explanation=f"Operating margin of {op_margin*100:.0f}% — strong profitability.",
                ))
            elif op_margin > 0:
                signals.append(SignalResult(
                    name="positive_margins", value=round(op_margin * 100, 1),
                    label=f"Operating Margin {op_margin*100:.0f}%",
                    direction="neutral",
                    explanation=f"Operating margin is positive at {op_margin*100:.0f}%.",
                ))
            else:
                score -= 10
                signals.append(SignalResult(
                    name="negative_margins", value=round(op_margin * 100, 1),
                    label=f"Negative Operating Margin ({op_margin*100:.0f}%)",
                    direction="bearish",
                    explanation=f"Operating margin is negative — the company is losing money on operations.",
                ))

            # Margin expansion vs prior
            if prior and prior.operating_margin is not None:
                expansion = op_margin - prior.operating_margin
                if expansion > 0.03:
                    score += 10
                    signals.append(SignalResult(
                        name="margin_expansion", value=round(expansion * 100, 1),
                        label=f"Margin expanding +{expansion*100:.1f}pp",
                        direction="bullish",
                        explanation=f"Operating margins expanded {expansion*100:.1f} percentage points — the business is becoming more profitable.",
                    ))
                elif expansion < -0.03:
                    score -= 15
                    signals.append(SignalResult(
                        name="margin_compression", value=round(expansion * 100, 1),
                        label=f"Margin compressing {expansion*100:.1f}pp",
                        direction="bearish",
                        explanation=f"Operating margins contracted {abs(expansion)*100:.1f} percentage points — profitability is deteriorating.",
                    ))

        # Debt-to-equity
        de = latest.debt_to_equity
        if de is not None:
            if de < 30:  # yfinance returns as %, so 30 = 0.3
                score += 10
                signals.append(SignalResult(
                    name="low_debt", value=round(de / 100, 2),
                    label=f"D/E ratio {de/100:.2f}",
                    direction="bullish",
                    explanation=f"Very low debt-to-equity ratio of {de/100:.2f} — strong balance sheet.",
                ))
            elif de > 200:
                score -= 10
                signals.append(SignalResult(
                    name="high_debt", value=round(de / 100, 2),
                    label=f"D/E ratio {de/100:.2f}",
                    direction="bearish",
                    explanation=f"Debt-to-equity ratio of {de/100:.2f} is elevated — financial leverage risk.",
                ))

        # Free cash flow
        fcf = latest.free_cash_flow
        if fcf is not None:
            if fcf > 0:
                score += 10
                signals.append(SignalResult(
                    name="positive_fcf", value=fcf,
                    label="Positive Free Cash Flow",
                    direction="bullish",
                    explanation=f"Generating ${fcf/1e6:.0f}M in free cash flow — the company funds itself.",
                ))
            else:
                score -= 10
                signals.append(SignalResult(
                    name="negative_fcf", value=fcf,
                    label="Negative Free Cash Flow",
                    direction="bearish",
                    explanation=f"Burning ${abs(fcf)/1e6:.0f}M in cash — dependent on external financing.",
                ))

        # EPS growth
        eps_growth = latest.eps_growth_yoy
        if eps_growth is not None:
            if eps_growth >= 0.15:
                score += 10
                signals.append(SignalResult(
                    name="strong_eps_growth", value=round(eps_growth * 100, 1),
                    label=f"EPS +{eps_growth*100:.0f}% YoY",
                    direction="bullish",
                    explanation=f"Earnings per share grew {eps_growth*100:.0f}% — profitability is accelerating.",
                ))
            elif eps_growth < 0:
                score -= 10
                signals.append(SignalResult(
                    name="eps_decline", value=round(eps_growth * 100, 1),
                    label=f"EPS {eps_growth*100:.0f}% YoY",
                    direction="bearish",
                    explanation=f"Earnings per share declined {abs(eps_growth)*100:.0f}% — earnings are deteriorating.",
                ))

        result.score = self.clamp(score)
        result.signals = signals
        result.raw_data = {
            "revenue": latest.revenue,
            "net_income": latest.net_income,
            "eps": latest.eps,
            "gross_margin": latest.gross_margin,
            "operating_margin": op_margin,
            "debt_to_equity": de,
            "free_cash_flow": fcf,
            "revenue_growth_yoy": rev_growth,
            "eps_growth_yoy": eps_growth,
        }
        return result
