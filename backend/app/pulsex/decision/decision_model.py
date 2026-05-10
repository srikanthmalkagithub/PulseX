"""Decision result contract for PulseX Phase 3 scaffold."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

from backend.app.pulsex.decision.decision_types import DecisionType


@dataclass(frozen=True)
class DecisionResult:
    """Independent decision output compatible with snapshot flow."""

    timestamp: datetime
    instrument: str
    decision: DecisionType = DecisionType.NO_TRADE
    direction: str = "NEUTRAL"
    confidence: int = 0
    reason: str = "Decision engine not activated"
    diagnostics: dict[str, Any] = field(default_factory=dict)
