"""Tick data contract for PulseX Phase 1."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Any


def _normalize_timestamp(value: datetime) -> datetime:
    """Ensure the timestamp is timezone-aware for deterministic processing."""
    if value.tzinfo is None or value.utcoffset() is None:
        raise ValueError("timestamp must be timezone-aware")
    return value


@dataclass(frozen=True)
class Tick:
    """Represents a single market tick event."""

    timestamp: datetime
    instrument: str
    price: float
    volume: int = 0
    source: str = "replay"

    def __post_init__(self) -> None:
        """Validate and normalize constructor values."""
        object.__setattr__(self, "timestamp", _normalize_timestamp(self.timestamp))
        if not self.instrument:
            raise ValueError("instrument must be a non-empty string")
        if self.volume < 0:
            raise ValueError("volume cannot be negative")

    def to_dict(self) -> dict[str, Any]:
        """Return a serializable representation of the tick."""
        return {
            "timestamp": self.timestamp.isoformat(),
            "instrument": self.instrument,
            "price": self.price,
            "volume": self.volume,
            "source": self.source,
        }
