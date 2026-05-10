"""Diagnostics placeholders for Phase 2 setup classification scaffold."""

from __future__ import annotations

from typing import Any


def placeholder_setup_diagnostics() -> dict[str, Any]:
    """Return default diagnostics without classification signals."""
    return {
        "structure_break_detected": False,
        "vwap_rejection": False,
        "ema_pullback_zone": False,
        "swing_level_test": False,
        "close_beyond_swing_level": False,
        "vwap_aligned": False,
        "body_strength_confirmed": False,
        "failed_breakout": False,
        "rejection_detected": False,
        "close_back_inside": False,
        "pullback_detected": False,
        "pullback_zone_vwap": False,
        "pullback_zone_ema": False,
        "structure_intact": False,
        "range_rejection_detected": False,
        "rejection_wick_present": False,
        "liquidity_sweep_detected": False,
        "sweep_wick_strength": 0.0,
        "reclaim_detected": False,
    }


def build_setup_diagnostics(
    *,
    structure_break_detected: bool,
    swing_level_test: bool,
    close_beyond_swing_level: bool = False,
    vwap_aligned: bool = False,
    body_strength_confirmed: bool = False,
    failed_breakout: bool = False,
    rejection_detected: bool = False,
    close_back_inside: bool = False,
    pullback_detected: bool = False,
    pullback_zone_vwap: bool = False,
    pullback_zone_ema: bool = False,
    structure_intact: bool = False,
    range_rejection_detected: bool = False,
    rejection_wick_present: bool = False,
    liquidity_sweep_detected: bool = False,
    sweep_wick_strength: float = 0.0,
    reclaim_detected: bool = False,
) -> dict[str, Any]:
    """Build setup diagnostics payload for setup classification scaffolding."""
    return {
        "structure_break_detected": structure_break_detected,
        "vwap_rejection": False,
        "ema_pullback_zone": False,
        "swing_level_test": swing_level_test,
        "close_beyond_swing_level": close_beyond_swing_level,
        "vwap_aligned": vwap_aligned,
        "body_strength_confirmed": body_strength_confirmed,
        "failed_breakout": failed_breakout,
        "rejection_detected": rejection_detected,
        "close_back_inside": close_back_inside,
        "pullback_detected": pullback_detected,
        "pullback_zone_vwap": pullback_zone_vwap,
        "pullback_zone_ema": pullback_zone_ema,
        "structure_intact": structure_intact,
        "range_rejection_detected": range_rejection_detected,
        "rejection_wick_present": rejection_wick_present,
        "liquidity_sweep_detected": liquidity_sweep_detected,
        "sweep_wick_strength": sweep_wick_strength,
        "reclaim_detected": reclaim_detected,
    }
