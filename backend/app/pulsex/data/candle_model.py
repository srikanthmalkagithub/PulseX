"""Candle data contract for PulseX Phase 1."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Any

from .tick_model import _normalize_timestamp


@dataclass(frozen=True)
class Candle:
    """Represents one completed one-minute candle."""

    timestamp: datetime
    instrument: str
    open: float
    high: float
    low: float
    close: float
    volume: int = 0
    source: str = "replay"

    def __post_init__(self) -> None:
        """Validate constructor values."""
        object.__setattr__(self, "timestamp", _normalize_timestamp(self.timestamp))
        if not self.instrument:
            raise ValueError("instrument must be a non-empty string")
        if self.volume < 0:
            raise ValueError("volume cannot be negative")
        if self.high < self.low:
            raise ValueError("high must be greater than or equal to low")
        if not (self.low <= self.open <= self.high):
            raise ValueError("open must be between low and high")
        if not (self.low <= self.close <= self.high):
            raise ValueError("close must be between low and high")

    def to_dict(self) -> dict[str, Any]:
        """Return a serializable representation of the candle."""
        return {
            "timestamp": self.timestamp.isoformat(),
            "instrument": self.instrument,
            "open": self.open,
            "high": self.high,
            "low": self.low,
            "close": self.close,
            "volume": self.volume,
            "source": self.source,
        }
