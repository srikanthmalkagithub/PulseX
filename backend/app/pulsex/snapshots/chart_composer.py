"""Pure chart JSON composition for PulseX (M4–M9); no file I/O."""

from __future__ import annotations

from collections.abc import Sequence
from datetime import datetime
from typing import Any

from backend.app.pulsex.data.candle_model import Candle
from backend.app.pulsex.decision.decision_model import DecisionResult
from backend.app.pulsex.intelligence.structure.swing_structure import build_chart_structure_block
from backend.app.pulsex.intelligence.structure.tuning_instrument_defaults import (
    build_tuning_diagnostics,
    resolve_instrument_tuning,
)
from backend.app.pulsex.snapshots.chart_markers import build_decision_chart_markers
from backend.app.pulsex.snapshots.chart_overlays import build_indicator_overlays

# M15: structure ``liquidity_events``; M13 ``zones``; M11 transitions; M9 swings; M8/M7 markers.
CHART_SCHEMA_VERSION = "2026.10"


def _candle_row(candle: Candle, *, is_sealed: bool) -> dict[str, Any]:
    return {
        "time": candle.timestamp.isoformat(),
        "open": candle.open,
        "high": candle.high,
        "low": candle.low,
        "close": candle.close,
        "volume": candle.volume,
        "is_sealed": is_sealed,
    }


def compose_chart_payload(
    *,
    candles: Sequence[Candle],
    instrument: str,
    timeframe: str,
    generated_at: datetime,
    schema_version: str = CHART_SCHEMA_VERSION,
    overlays: list[dict[str, Any]] | None = None,
    markers: list[dict[str, Any]] | None = None,
    structure: dict[str, Any] | None = None,
    decision_result: DecisionResult | None = None,
    source: str = "pulsex_snapshot_step",
    provenance: dict[str, Any] | None = None,
    sealed_by_default: bool = True,
) -> dict[str, Any]:
    """
    Build the chart data object (API wraps this in { available, data, message }).

    overlays: if None, server builds VWAP + EMA20 + EMA50 from ``candles``; if set,
    uses the provided list (tests / special cases).
    markers: if None, built from ``decision_result`` and latest candle only; if set, uses
    the provided list (M8: accumulated history from ``PulseXSnapshotService``, or tests).
    structure: if None, built from sealed ``candles`` via swing intelligence (M9); if set,
    uses the provided dict (tests / special cases).
    """
    rows = [_candle_row(c, is_sealed=sealed_by_default) for c in candles]
    prov = dict(provenance) if provenance else {}
    prov.setdefault("candle_count", len(rows))
    prov.setdefault("timeframe", timeframe)
    tuning = resolve_instrument_tuning(instrument)
    overlay_rows = build_indicator_overlays(candles, timeframe) if overlays is None else list(overlays)
    if markers is not None:
        marker_rows = list(markers)
    else:
        marker_rows = build_decision_chart_markers(
            candles,
            decision_result,
            min_confidence=int(tuning["marker_confidence_threshold"]),
        )
    structure_block = (
        build_chart_structure_block(candles, instrument=instrument) if structure is None else dict(structure)
    )
    return {
        "schema_version": schema_version,
        "generated_at": generated_at.isoformat(),
        "instrument": instrument,
        "timeframe": timeframe,
        "candles": rows,
        "overlays": overlay_rows,
        "markers": marker_rows,
        "structure": structure_block,
        "tuning_diagnostics": build_tuning_diagnostics(
            instrument,
            swing_filter=tuning["swing_filter"],
            bos_config=tuning["bos_config"],
            liquidity_config=tuning["liquidity_config"],
            marker_confidence_threshold=int(tuning["marker_confidence_threshold"]),
            marker_dedupe_seconds=float(tuning["marker_dedupe_seconds"]),
        ),
        "source": source,
        "provenance": prov,
    }
