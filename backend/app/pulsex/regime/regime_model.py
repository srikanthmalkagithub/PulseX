"""Regime model contracts for PulseX Phase 1."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Any


@dataclass(frozen=True)
class RegimeScoreResult:
    """Holds deterministic score outputs and condition diagnostics."""

    bull_trend: int
    bear_trend: int
    chop: int
    diagnostics: dict[str, Any]


@dataclass(frozen=True)
class RegimeResult:
    """Final classified regime output for one completed candle."""

    timestamp: datetime
    instrument: str
    regime: str
    direction: str
    confidence: int
    scores: dict[str, int]
    allowed_behaviors: list[str]
    blocked_behaviors: list[str]
    reason: str
    diagnostics: dict[str, Any]
