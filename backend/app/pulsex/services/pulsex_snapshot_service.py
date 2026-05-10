"""Snapshot service for PulseX Phase 1."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from backend.app.pulsex.data.candle_model import Candle
from backend.app.pulsex.decision.decision_engine import DecisionEngine
from backend.app.pulsex.regime.regime_model import RegimeResult
from backend.app.pulsex.schema import SNAPSHOT_SCHEMA_VERSION
from backend.app.pulsex.setup.setup_engine import SetupEngine
from backend.app.pulsex.snapshots.chart_composer import compose_chart_payload
from backend.app.pulsex.snapshots.chart_markers import (
    DEFAULT_CHART_MARKER_HISTORY_MAX,
    accumulate_chart_marker_history,
    build_decision_chart_markers,
)
from backend.app.pulsex.snapshots.chart_session import chart_marker_session_changed
from backend.app.pulsex.snapshots.composer import compose_snapshot
from backend.app.pulsex.storage.snapshot_writer import atomic_write_json

DEFAULT_SNAPSHOT_OUTPUT = Path("logs/pulsex/latest_snapshot.json")


def companion_chart_path(full_snapshot_path: str | Path) -> Path:
    """Chart JSON next to the full snapshot (production: latest_snapshot.json → latest_chart.json)."""
    p = Path(full_snapshot_path)
    if p.name == "latest_snapshot.json":
        return p.parent / "latest_chart.json"
    return p.parent / f"{p.stem}_chart{p.suffix}"


def companion_phase1_snapshot_path(full_snapshot_path: str | Path) -> Path:
    """Derive phase1 snapshot path next to the full snapshot (e.g. latest_snapshot.json -> latest_snapshot_phase1.json)."""
    p = Path(full_snapshot_path)
    return p.parent / f"{p.stem}_phase1{p.suffix}"


class PulseXSnapshotService:
    """Evaluates setup/decision once per step; composes and persists full + phase1 snapshots atomically per file."""

    def __init__(self) -> None:
        self._setup_engine = SetupEngine()
        self._decision_engine = DecisionEngine()
        # M8: chart file carries rolling marker history; isolated from engine state.
        self._chart_marker_history: list[dict[str, Any]] = []
        # M9: IST calendar day; reset marker history on new day.
        self._chart_marker_session_key: str | None = None

    def write_latest(
        self,
        candles: list[Candle],
        result: RegimeResult,
        close: float,
        output_path: str | Path = DEFAULT_SNAPSHOT_OUTPUT,
    ) -> dict[str, Any]:
        """
        Compose full and phase1 payloads from the same engine outputs, write both files, return full payload.

        API reads these files read-only; no per-request engine runs.
        """
        setup_result = self._setup_engine.evaluate(candles=candles, regime_result=result)
        decision_result = self._decision_engine.evaluate(regime_result=result, setup_result=setup_result)
        full_payload = compose_snapshot(
            schema_version=SNAPSHOT_SCHEMA_VERSION,
            regime_result=result,
            close=close,
            setup_result=setup_result,
            decision_result=decision_result,
            profile="full",
        )
        phase1_payload = compose_snapshot(
            schema_version=SNAPSHOT_SCHEMA_VERSION,
            regime_result=result,
            close=close,
            setup_result=setup_result,
            decision_result=decision_result,
            profile="phase1",
        )
        out = Path(output_path)
        atomic_write_json(out, full_payload)
        atomic_write_json(companion_phase1_snapshot_path(out), phase1_payload)
        if candles:
            new_session_key, session_reset = chart_marker_session_changed(
                self._chart_marker_session_key,
                candles[-1],
            )
            if session_reset:
                self._chart_marker_history = []
            self._chart_marker_session_key = new_session_key

            step_markers = build_decision_chart_markers(candles, decision_result)
            self._chart_marker_history = accumulate_chart_marker_history(
                self._chart_marker_history,
                step_markers,
                max_markers=DEFAULT_CHART_MARKER_HISTORY_MAX,
            )
            chart_payload = compose_chart_payload(
                candles=candles,
                instrument=result.instrument,
                timeframe="1m",
                generated_at=candles[-1].timestamp,
                decision_result=decision_result,
                markers=self._chart_marker_history,
                source="pulsex_replay",
                provenance={"snapshot_path": str(out)},
            )
            atomic_write_json(companion_chart_path(out), chart_payload)
        return full_payload
