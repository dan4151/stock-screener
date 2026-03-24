"""
Earnings revision screener + composite score calculator.
Revision score is weighted 30% — the most important single signal.
"""
import logging
from typing import Optional

from backend.screeners.base import BaseScreener, ScreenerResult, SignalResult
from backend.data.earnings import get_revision_data

logger = logging.getLogger(__name__)


class RevisionScreener(BaseScreener):
    name = "revision"

    def score(self, ticker: str, **kwargs) -> ScreenerResult:
        result = ScreenerResult(ticker=ticker)
        data = get_revision_data(ticker)

        if not data:
            result.score = 50.0  # neutral — no data
            result.signals.append(SignalResult(
                name="no_revision_data", value=0,
                label="No revision data",
                direction="neutral",
                explanation="No earnings estimate revision data available — defaulting to neutral.",
            ))
            return result

        score = 50.0
        signals = []
        total_ups = 0
        total_downs = 0
        eps_improving_periods = 0

        for period, d in data.items():
            ups = d.get("num_revisions_up") or 0
            downs = d.get("num_revisions_down") or 0
            consensus = d.get("consensus_eps")
            ago_30 = d.get("eps_estimate_30d_ago")
            ago_60 = d.get("eps_estimate_60d_ago")

            total_ups += ups
            total_downs += downs

            # Estimate direction vs 30 days ago
            if consensus is not None and ago_30 is not None and ago_30 != 0:
                change_pct = (consensus - ago_30) / abs(ago_30)
                period_label = period.replace("_", " ").title()

                if change_pct > 0.02:  # >2% revision up
                    score += 10
                    eps_improving_periods += 1
                    signals.append(SignalResult(
                        name=f"revision_up_{period}", value=round(change_pct * 100, 1),
                        label=f"{period_label} EPS raised +{change_pct*100:.1f}%",
                        direction="bullish",
                        explanation=f"Analysts raised their {period_label} EPS estimate by {change_pct*100:.1f}% over the past 30 days — positive earnings momentum.",
                    ))
                elif change_pct < -0.02:
                    score -= 20
                    signals.append(SignalResult(
                        name=f"revision_down_{period}", value=round(change_pct * 100, 1),
                        label=f"{period_label} EPS cut {change_pct*100:.1f}%",
                        direction="bearish",
                        explanation=f"Analysts CUT their {period_label} EPS estimate by {abs(change_pct)*100:.1f}% — earnings expectations are deteriorating.",
                    ))

            # Acceleration: is revision activity speeding up?
            if consensus is not None and ago_30 is not None and ago_60 is not None:
                if ago_30 != 0 and ago_60 != 0:
                    recent_change = (consensus - ago_30) / abs(ago_30)
                    older_change = (ago_30 - ago_60) / abs(ago_60)
                    if recent_change > 0 and recent_change > older_change:
                        score += 15  # bonus for accelerating revisions
                        signals.append(SignalResult(
                            name=f"revision_accelerating_{period}", value=round(recent_change * 100, 1),
                            label=f"Revisions accelerating ({period_label.split()[0]})",
                            direction="bullish",
                            explanation=f"Estimate revisions are accelerating upward — momentum in analyst confidence.",
                        ))

        # Ratio score: ups vs downs
        if total_ups + total_downs > 0:
            ratio = total_ups / (total_ups + total_downs)
            if ratio > 0.70:
                score += 10
                signals.append(SignalResult(
                    name="revision_ratio_bullish", value=round(ratio * 100, 0),
                    label=f"{total_ups} upgrades vs {total_downs} downgrades",
                    direction="bullish",
                    explanation=f"{total_ups} analysts raised estimates vs {total_downs} cuts — consensus is improving.",
                ))
            elif ratio < 0.30:
                score -= 15
                signals.append(SignalResult(
                    name="revision_ratio_bearish", value=round(ratio * 100, 0),
                    label=f"{total_ups} upgrades vs {total_downs} downgrades",
                    direction="bearish",
                    explanation=f"More analysts are cutting estimates ({total_downs}) than raising them ({total_ups}).",
                ))

        result.score = self.clamp(score)
        result.signals = signals
        result.raw_data = {
            "total_ups": total_ups,
            "total_downs": total_downs,
            "periods": data,
        }
        return result
