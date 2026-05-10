"""Replay orchestration service for PulseX Phase 1."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from backend.app.pulsex.data.candle_model import Candle
from backend.app.pulsex.data.replay_loader import load_replay_candles
from backend.app.pulsex.pipeline.pulse_pipeline import PulsePipeline
from backend.app.pulsex.regime.regime_engine import RegimeEngine
from backend.app.pulsex.services.pulsex_snapshot_service import (
    PulseXSnapshotService,
    companion_chart_path,
    companion_phase1_snapshot_path,
)
from backend.app.pulsex.storage.snapshot_writer import atomic_write_json

DEFAULT_REPLAY_OUTPUT = Path("logs/pulsex_replay/replay_result.json")
DEFAULT_SNAPSHOT_OUTPUT = Path("logs/pulsex/latest_snapshot.json")


class PulseXReplayService:
    """Runs candle-by-candle deterministic replay and stores output rows."""

    def __init__(self) -> None:
        self._engines: dict[str, RegimeEngine] = {}
        self._histories: dict[str, list[Candle]] = {}
        self._snapshot_service = PulseXSnapshotService()
        self._pipeline = PulsePipeline(snapshot_service=self._snapshot_service)

    def _engine_for(self, instrument: str) -> RegimeEngine:
        if instrument not in self._engines:
            self._engines[instrument] = RegimeEngine(instrument=instrument)
            self._histories[instrument] = []
        return self._engines[instrument]

    def run(
        self,
        csv_path: str | Path,
        output_path: str | Path = DEFAULT_REPLAY_OUTPUT,
        snapshot_output_path: str | Path = DEFAULT_SNAPSHOT_OUTPUT,
    ) -> list[dict[str, Any]]:
        """Replay one CSV sequentially and write all per-candle regime rows."""
        candles = load_replay_candles(csv_path)
        rows: list[dict[str, Any]] = []
        latest_snapshot: dict[str, Any] | None = None

        for candle in candles:
            engine = self._engine_for(candle.instrument)
            history = self._histories[candle.instrument]
            history.append(candle)
            latest_snapshot, result = self._pipeline.run_step(
                regime_engine=engine,
                candles=history,
                close=candle.close,
                output_path=snapshot_output_path,
            )
            rows.append(
                {
                    "timestamp": candle.timestamp.isoformat(),
                    "instrument": candle.instrument,
                    "close": candle.close,
                    "raw_regime": result.diagnostics.get("raw_regime", result.regime),
                    "regime": result.regime,
                    "stable_regime": result.diagnostics.get("stable_regime", result.regime),
                    "direction": result.direction,
                    "confidence": result.confidence,
                    "scores": result.scores,
                    "reason": result.reason,
                    "diagnostics": result.diagnostics,
                }
            )

        atomic_write_json(output_path, rows)
        if latest_snapshot is None:
            atomic_write_json(snapshot_output_path, {})
            atomic_write_json(companion_phase1_snapshot_path(snapshot_output_path), {})
            chart_path = companion_chart_path(snapshot_output_path)
            if chart_path.exists():
                chart_path.unlink()
        return rows
