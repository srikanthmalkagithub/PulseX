"""Instrument-specific conservative M23 tuning profiles and read-only diagnostics."""

from __future__ import annotations

from typing import Any

from backend.app.pulsex.intelligence.structure.bos_choch import StructureBreakConfig
from backend.app.pulsex.intelligence.structure.liquidity_sweeps import LiquiditySweepConfig
from backend.app.pulsex.intelligence.structure.swing_structure import SwingFilterConfig

DEFAULT_MARKER_DEDUPE_SECONDS = 0.0
DEFAULT_MARKER_CONFIDENCE_THRESHOLD = 42

DEFAULT_TUNING = {
    "swing_filter": SwingFilterConfig(),
    "bos_config": StructureBreakConfig(),
    "liquidity_config": LiquiditySweepConfig(),
    "marker_confidence_threshold": DEFAULT_MARKER_CONFIDENCE_THRESHOLD,
    "marker_dedupe_seconds": DEFAULT_MARKER_DEDUPE_SECONDS,
}

NIFTY_TUNING = {
    "swing_filter": SwingFilterConfig(
        min_same_kind_separation_bars=4,
        min_prominence_atr_mult=0.16,
    ),
    "bos_config": StructureBreakConfig(
        min_close_beyond=0.0,
        min_bars_between_same_direction=2,
        min_displacement_atr_mult=0.16,
    ),
    "liquidity_config": LiquiditySweepConfig(
        min_penetration=0.0,
        max_chop_narrow_bars=7,
        narrow_range_atr_fraction=0.38,
    ),
    "marker_confidence_threshold": 44,
    "marker_dedupe_seconds": 20.0,
}

SENSEX_TUNING = {
    "swing_filter": SwingFilterConfig(
        min_same_kind_separation_bars=5,
        min_prominence_atr_mult=0.22,
    ),
    "bos_config": StructureBreakConfig(
        min_close_beyond=0.0,
        min_bars_between_same_direction=2,
        min_displacement_atr_mult=0.22,
    ),
    "liquidity_config": LiquiditySweepConfig(
        min_penetration=0.0,
        max_chop_narrow_bars=8,
        narrow_range_atr_fraction=0.40,
    ),
    "marker_confidence_threshold": 48,
    "marker_dedupe_seconds": 30.0,
}

INSTRUMENT_TUNING_DEFAULTS = {
    "NIFTY": NIFTY_TUNING,
    "SENSEX": SENSEX_TUNING,
}


def resolve_instrument_tuning(instrument: str | None) -> dict[str, Any]:
    """Return the active tuning profile for a supported instrument, else generic M22 defaults."""
    key = str(instrument or "").strip().upper()
    selected = INSTRUMENT_TUNING_DEFAULTS.get(key)
    merged = dict(DEFAULT_TUNING)
    if selected:
        merged.update(selected)
    return merged


def build_tuning_diagnostics(
    instrument: str | None,
    *,
    swing_filter: SwingFilterConfig,
    bos_config: StructureBreakConfig,
    liquidity_config: LiquiditySweepConfig,
    marker_confidence_threshold: int,
    marker_dedupe_seconds: float,
) -> dict[str, Any]:
    """Serialize active M22/M23 tuning into a lightweight read-only operator block."""
    return {
        "instrument": str(instrument or "").strip().upper() or "DEFAULT",
        "swing_spacing_bars": int(swing_filter.min_same_kind_separation_bars),
        "prominence_atr_multiplier": float(swing_filter.min_prominence_atr_mult),
        "bos_displacement_atr_multiplier": float(bos_config.min_displacement_atr_mult),
        "bos_min_bars_between_same_direction": int(bos_config.min_bars_between_same_direction),
        "sweep_chop_gate_enabled": int(liquidity_config.max_chop_narrow_bars) < 999,
        "sweep_chop_max_narrow_bars": int(liquidity_config.max_chop_narrow_bars),
        "sweep_chop_narrow_range_atr_fraction": float(liquidity_config.narrow_range_atr_fraction),
        "marker_confidence_threshold": int(marker_confidence_threshold),
        "marker_dedupe_seconds": float(marker_dedupe_seconds),
    }
