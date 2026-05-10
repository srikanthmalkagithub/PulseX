"""Setup type constants for Phase 2 scaffolding."""

from __future__ import annotations

from enum import StrEnum


class SetupType(StrEnum):
    """Supported setup classifications (scaffold-only in P2-00)."""

    BREAKOUT_ATTEMPT = "BREAKOUT_ATTEMPT"
    BREAKOUT_CONFIRMED = "BREAKOUT_CONFIRMED"
    FAILED_BREAKOUT = "FAILED_BREAKOUT"
    PULLBACK = "PULLBACK"
    RANGE_REJECTION = "RANGE_REJECTION"
    LIQUIDITY_SWEEP = "LIQUIDITY_SWEEP"
    NONE = "NONE"


SETUP_PRIORITY: tuple[SetupType, ...] = (
    SetupType.FAILED_BREAKOUT,
    SetupType.LIQUIDITY_SWEEP,
    SetupType.BREAKOUT_CONFIRMED,
    SetupType.BREAKOUT_ATTEMPT,
    SetupType.PULLBACK,
    SetupType.RANGE_REJECTION,
    SetupType.NONE,
)
