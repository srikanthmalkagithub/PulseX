"""Setup result contract for Phase 2 scaffold."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

from backend.app.pulsex.setup.setup_types import SetupType


@dataclass(frozen=True)
class SetupResult:
    """Independent setup classification output compatible with snapshot flow."""

    timestamp: datetime
    instrument: str
    setup_type: SetupType = SetupType.NONE
    setup_direction: str = "NEUTRAL"
    confidence: int = 0
    context: dict[str, Any] = field(default_factory=dict)
    reason: str = "setup classification not implemented"
    diagnostics: dict[str, Any] = field(default_factory=dict)
