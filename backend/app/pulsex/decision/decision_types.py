"""Decision type definitions for PulseX Phase 3 scaffold."""

from __future__ import annotations

from enum import StrEnum


class DecisionType(StrEnum):
    """Supported decision classifications (scaffold-only in P3-00)."""

    NO_TRADE = "NO_TRADE"
    WATCH_BUY = "WATCH_BUY"
    WATCH_SELL = "WATCH_SELL"
    BUY = "BUY"
    SELL = "SELL"
