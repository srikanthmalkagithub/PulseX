"""Versioned snapshot composition (M2) separate from persistence."""

from __future__ import annotations

from backend.app.pulsex.snapshots.chart_composer import CHART_SCHEMA_VERSION, compose_chart_payload
from backend.app.pulsex.snapshots.chart_markers import (
    DEFAULT_CHART_MARKER_HISTORY_MAX,
    accumulate_chart_marker_history,
    build_decision_chart_markers,
)
from backend.app.pulsex.snapshots.chart_overlays import build_indicator_overlays
from backend.app.pulsex.snapshots.composer import SnapshotProfile, compose_snapshot

__all__ = [
    "CHART_SCHEMA_VERSION",
    "DEFAULT_CHART_MARKER_HISTORY_MAX",
    "SnapshotProfile",
    "accumulate_chart_marker_history",
    "build_decision_chart_markers",
    "build_indicator_overlays",
    "compose_chart_payload",
    "compose_snapshot",
]
