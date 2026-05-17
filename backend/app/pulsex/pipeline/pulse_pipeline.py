"""M1 pipeline shell: ordered orchestration without changing engine logic."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from backend.app.pulsex.data.candle_model import Candle
from backend.app.pulsex.regime.regime_engine import RegimeEngine
from backend.app.pulsex.regime.regime_model import RegimeResult
from backend.app.pulsex.services.pulsex_snapshot_service import (
    DEFAULT_SNAPSHOT_OUTPUT,
    PulseXSnapshotService,
)


class PulsePipeline:
    """
    One evaluation step over accumulated candle history.

    Order (fixed):
      1. RegimeEngine.evaluate(candles)
      2. PulseXSnapshotService.write_latest(...) — setup + decision unchanged

    Inject ``snapshot_service`` to preserve DecisionEngine / SetupEngine state across steps
    (e.g. replay must share one service instance).
    """

    def __init__(self, snapshot_service: PulseXSnapshotService | None = None) -> None:
        self._snapshot_service = snapshot_service or PulseXSnapshotService()

    def run_step(
        self,
        *,
        regime_engine: RegimeEngine,
        candles: list[Candle],
        close: float,
        output_path: str | Path = DEFAULT_SNAPSHOT_OUTPUT,
        snapshot_metadata: dict[str, Any] | None = None,
        diagnostics_overrides: dict[str, Any] | None = None,
    ) -> tuple[dict[str, Any], RegimeResult]:
        """Evaluate regime once, persist snapshot, return payload and regime result."""
        if not candles:
            raise ValueError("candles must be non-empty")
        regime_result = regime_engine.evaluate(candles)
        payload = self._snapshot_service.write_latest(
            candles=candles,
            result=regime_result,
            close=close,
            output_path=output_path,
            snapshot_metadata=snapshot_metadata,
            diagnostics_overrides=diagnostics_overrides,
        )
        return payload, regime_result
