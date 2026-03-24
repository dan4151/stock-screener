"""
Insider signal screener.
Insider BUYING is meaningful; selling is generally noise.
"""
import logging

from backend.screeners.base import BaseScreener, ScreenerResult, SignalResult
from backend.data.insider import get_insider_summary

logger = logging.getLogger(__name__)


class InsiderScreener(BaseScreener):
    name = "insider"

    def score(self, ticker: str, **kwargs) -> ScreenerResult:
        result = ScreenerResult(ticker=ticker)
        summary = get_insider_summary(ticker, days=90)

        score = 50.0  # neutral baseline
        signals = []

        net_buy = summary["net_buy_value"]
        buy_count = summary["buy_count"]
        sell_count = summary["sell_count"]

        if buy_count == 0 and sell_count == 0:
            result.score = 50.0
            result.signals.append(SignalResult(
                name="no_insider_activity", value=0,
                label="No insider activity",
                direction="neutral",
                explanation="No insider transactions in the last 90 days — neutral signal.",
            ))
            return result

        # Net buying is positive
        if net_buy > 0:
            # Scale: $100k = +10, $500k = +20, $1M+ = +30
            if net_buy >= 1_000_000:
                score += 30
            elif net_buy >= 500_000:
                score += 20
            else:
                score += 10
            signals.append(SignalResult(
                name="net_insider_buying", value=net_buy,
                label=f"Net insider buying ${net_buy/1000:.0f}K",
                direction="bullish",
                explanation=f"Insiders have been net buyers of ${net_buy/1000:.0f}K in the last 90 days — insiders have an informational edge.",
            ))
        elif net_buy < 0:
            score -= 10
            signals.append(SignalResult(
                name="net_insider_selling", value=net_buy,
                label=f"Net insider selling ${abs(net_buy)/1000:.0f}K",
                direction="bearish",
                explanation=f"Net insider selling of ${abs(net_buy)/1000:.0f}K — though selling can happen for many reasons (taxes, diversification).",
            ))

        # Cluster buying bonus
        if summary["cluster_buying"]:
            score += 25
            signals.append(SignalResult(
                name="cluster_buying", value=summary["unique_buyers"],
                label=f"Cluster buying ({summary['unique_buyers']} insiders)",
                direction="bullish",
                explanation=f"{summary['unique_buyers']} separate insiders bought shares recently — a strong conviction signal when multiple insiders act simultaneously.",
            ))

        # CEO/CFO buying bonus
        if summary["ceo_cfo_buying"]:
            score += 15
            signals.append(SignalResult(
                name="ceo_cfo_buying", value=1,
                label="CEO/CFO purchased shares",
                direction="bullish",
                explanation="The CEO or CFO personally bought shares — executives know the business best and risk their own money here.",
            ))

        # Heavy selling penalty
        if summary["heavy_selling"]:
            score -= 20
            signals.append(SignalResult(
                name="heavy_insider_selling", value=sell_count,
                label=f"Heavy selling ({sell_count} transactions)",
                direction="bearish",
                explanation=f"Multiple insiders selling heavily — while not always meaningful, {sell_count} sell transactions is notable.",
            ))

        result.score = self.clamp(score)
        result.signals = signals
        result.raw_data = summary
        return result
