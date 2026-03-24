"""Base screener class."""
from dataclasses import dataclass, field
from typing import List, Optional


@dataclass
class SignalResult:
    name: str
    value: float
    label: str
    direction: str  # "bullish", "bearish", "neutral"
    explanation: str
    weight: float = 1.0


@dataclass
class ScreenerResult:
    ticker: str
    score: float = 0.0
    signals: List[SignalResult] = field(default_factory=list)
    risk_flags: List[str] = field(default_factory=list)
    raw_data: dict = field(default_factory=dict)


class BaseScreener:
    """Abstract base — each screener returns a ScreenerResult."""

    name: str = "base"

    def score(self, ticker: str, **kwargs) -> ScreenerResult:
        raise NotImplementedError

    @staticmethod
    def clamp(value: float, lo: float = 0.0, hi: float = 100.0) -> float:
        return max(lo, min(hi, value))

    @staticmethod
    def scale(value: float, min_val: float, max_val: float) -> float:
        """Linear scale value to 0-100."""
        if max_val == min_val:
            return 50.0
        return BaseScreener.clamp((value - min_val) / (max_val - min_val) * 100)
