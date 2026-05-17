"""Targeted M23 tests for instrument tuning defaults and diagnostics serialization."""

from __future__ import annotations

from backend.app.pulsex.intelligence.structure.tuning_instrument_defaults import (
    build_tuning_diagnostics,
    resolve_instrument_tuning,
)


def test_resolve_instrument_tuning_returns_conservative_nifty_defaults() -> None:
    tuning = resolve_instrument_tuning("NIFTY")
    assert tuning["swing_filter"].min_same_kind_separation_bars == 4
    assert tuning["swing_filter"].min_prominence_atr_mult == 0.16
    assert tuning["bos_config"].min_displacement_atr_mult == 0.16
    assert tuning["liquidity_config"].max_chop_narrow_bars == 7
    assert tuning["marker_confidence_threshold"] == 44
    assert tuning["marker_dedupe_seconds"] == 20.0


def test_resolve_instrument_tuning_returns_conservative_sensex_defaults() -> None:
    tuning = resolve_instrument_tuning("SENSEX")
    assert tuning["swing_filter"].min_same_kind_separation_bars == 5
    assert tuning["swing_filter"].min_prominence_atr_mult == 0.22
    assert tuning["bos_config"].min_displacement_atr_mult == 0.22
    assert tuning["liquidity_config"].max_chop_narrow_bars == 8
    assert tuning["marker_confidence_threshold"] == 48
    assert tuning["marker_dedupe_seconds"] == 30.0


def test_build_tuning_diagnostics_is_lightweight_and_read_only() -> None:
    tuning = resolve_instrument_tuning("NIFTY")
    diagnostics = build_tuning_diagnostics(
        "NIFTY",
        swing_filter=tuning["swing_filter"],
        bos_config=tuning["bos_config"],
        liquidity_config=tuning["liquidity_config"],
        marker_confidence_threshold=tuning["marker_confidence_threshold"],
        marker_dedupe_seconds=tuning["marker_dedupe_seconds"],
    )
    assert diagnostics == {
        "instrument": "NIFTY",
        "swing_spacing_bars": 4,
        "prominence_atr_multiplier": 0.16,
        "bos_displacement_atr_multiplier": 0.16,
        "bos_min_bars_between_same_direction": 2,
        "sweep_chop_gate_enabled": True,
        "sweep_chop_max_narrow_bars": 7,
        "sweep_chop_narrow_range_atr_fraction": 0.38,
        "marker_confidence_threshold": 44,
        "marker_dedupe_seconds": 20.0,
    }
