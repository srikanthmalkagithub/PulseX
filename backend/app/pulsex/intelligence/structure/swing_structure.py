"""
Confirmed swing highs/lows and HH / HL / LH / LL labels (M9).

Pure, deterministic, no lookahead: a swing at index ``i`` is emitted only when
``i + right < len(candles)`` (right-side bars exist in the sealed series).
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any, Literal

from backend.app.pulsex.data.candle_model import Candle
from backend.app.pulsex.intelligence.structure.bos_choch import (
    StructureBreakConfig,
    detect_structure_transitions,
)
from backend.app.pulsex.intelligence.structure.zones import build_structure_zones

DEFAULT_SWING_LEFT = 2
DEFAULT_SWING_RIGHT = 2

STRUCTURE_BLOCK_SCHEMA = "pulsex.structure.v3"

SwingKind = Literal["swing_high", "swing_low"]
StructureLabel = Literal["HH", "HL", "LH", "LL"]


@dataclass(frozen=True)
class ConfirmedSwing:
    """Intermediate swing pivot before HH/HL/LH/LL labeling."""

    candle_index: int
    time_iso: str
    kind: SwingKind
    price: float


def _is_swing_high(highs: list[float], i: int, left: int, right: int) -> bool:
    center = highs[i]
    for j in range(i - left, i + right + 1):
        if j == i:
            continue
        if highs[j] >= center:
            return False
    return True


def _is_swing_low(lows: list[float], i: int, left: int, right: int) -> bool:
    center = lows[i]
    for j in range(i - left, i + right + 1):
        if j == i:
            continue
        if lows[j] <= center:
            return False
    return True


def detect_confirmed_swings(
    candles: Sequence[Candle],
    *,
    left: int = DEFAULT_SWING_LEFT,
    right: int = DEFAULT_SWING_RIGHT,
) -> list[ConfirmedSwing]:
    """
    Return strictly confirmed swings only (indices ``i`` with ``i >= left`` and
    ``i + right < len``). No future bars referenced beyond the sealed series end.
    """
    if left < 0 or right < 0:
        raise ValueError("left and right must be non-negative")
    n = len(candles)
    if n == 0:
        return []
    highs = [c.high for c in candles]
    lows = [c.low for c in candles]
    out: list[ConfirmedSwing] = []
    last_index = n - 1 - right
    if last_index < left:
        return []
    for i in range(left, last_index + 1):
        c = candles[i]
        t = c.timestamp.isoformat()
        if _is_swing_high(highs, i, left, right):
            out.append(ConfirmedSwing(candle_index=i, time_iso=t, kind="swing_high", price=c.high))
        if _is_swing_low(lows, i, left, right):
            out.append(ConfirmedSwing(candle_index=i, time_iso=t, kind="swing_low", price=c.low))
    out.sort(key=lambda s: (s.candle_index, 0 if s.kind == "swing_high" else 1))
    return out


def label_swing_sequence(swings: Sequence[ConfirmedSwing]) -> list[dict[str, Any]]:
    """
    Attach HH/LH to swing highs and HL/LL to swing lows (chronological per kind).

    First pivot of each kind has ``label: null``. Equal price vs prior → ``null``.
    """
    highs = [s for s in swings if s.kind == "swing_high"]
    lows = [s for s in swings if s.kind == "swing_low"]

    def label_highs() -> list[dict[str, Any]]:
        rows: list[dict[str, Any]] = []
        prev: ConfirmedSwing | None = None
        for s in highs:
            label: StructureLabel | None = None
            if prev is not None:
                if s.price > prev.price:
                    label = "HH"
                elif s.price < prev.price:
                    label = "LH"
            rows.append(_observation_dict(s, label))
            prev = s
        return rows

    def label_lows() -> list[dict[str, Any]]:
        rows: list[dict[str, Any]] = []
        prev: ConfirmedSwing | None = None
        for s in lows:
            label: StructureLabel | None = None
            if prev is not None:
                if s.price > prev.price:
                    label = "HL"
                elif s.price < prev.price:
                    label = "LL"
            rows.append(_observation_dict(s, label))
            prev = s
        return rows

    labeled_highs = label_highs()
    labeled_lows = label_lows()
    merged = labeled_highs + labeled_lows
    merged.sort(key=lambda r: (r["candle_index"], 0 if r["kind"] == "swing_high" else 1))
    return merged


def _observation_dict(s: ConfirmedSwing, label: StructureLabel | None) -> dict[str, Any]:
    return {
        "candle_index": s.candle_index,
        "time": s.time_iso,
        "kind": s.kind,
        "price": float(s.price),
        "label": label,
    }


def build_chart_structure_block(
    candles: Sequence[Candle],
    *,
    left: int = DEFAULT_SWING_LEFT,
    right: int = DEFAULT_SWING_RIGHT,
    break_config: StructureBreakConfig | None = None,
) -> dict[str, Any]:
    """Versioned structure DTO for the chart payload (swings, transitions, M13 zones)."""
    swings = detect_confirmed_swings(candles, left=left, right=right)
    observations = label_swing_sequence(swings)
    transitions = detect_structure_transitions(
        candles,
        observations,
        swing_right=right,
        config=break_config,
    )
    zones = build_structure_zones(candles, observations, swing_right=right)
    return {
        "schema": STRUCTURE_BLOCK_SCHEMA,
        "swing_left": left,
        "swing_right": right,
        "observations": observations,
        "transitions": transitions,
        "zones": zones,
    }
