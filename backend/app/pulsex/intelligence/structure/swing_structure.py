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
from backend.app.pulsex.intelligence.structure.liquidity_sweeps import (
    LiquiditySweepConfig,
    build_liquidity_events,
)
from backend.app.pulsex.intelligence.structure.zones import build_structure_zones, merge_overlapping_zones

DEFAULT_SWING_LEFT = 2
DEFAULT_SWING_RIGHT = 2

STRUCTURE_BLOCK_SCHEMA = "pulsex.structure.v6"

ConfidenceTier = Literal["LOW", "MEDIUM", "HIGH"]
SwingKind = Literal["swing_high", "swing_low"]
StructureLabel = Literal["HH", "HL", "LH", "LL"]


@dataclass(frozen=True)
class ConfirmedSwing:
    """Intermediate swing pivot before HH/HL/LH/LL labeling."""

    candle_index: int
    time_iso: str
    kind: SwingKind
    price: float


@dataclass(frozen=True)
class SwingFilterConfig:
    """M22: reduce micro-swing noise and same-kind clustering (pure post-filter on pivots)."""

    min_same_kind_separation_bars: int = 3
    """Minimum bar distance between consecutive swings of the same kind (keep stronger pivot)."""
    min_prominence_atr_mult: float = 0.0
    """If > 0, drop swings whose wick prominence is below this multiple of ATR at the pivot bar."""


def _bar_true_range(candles: Sequence[Candle], i: int) -> float:
    c = candles[i]
    prev_close = candles[i - 1].close if i > 0 else c.open
    return max(c.high - c.low, abs(c.high - prev_close), abs(c.low - prev_close))


def _atr_simple(candles: Sequence[Candle], end_i: int, length: int = 14) -> float:
    start = max(0, end_i - length + 1)
    acc = 0.0
    for i in range(start, end_i + 1):
        acc += _bar_true_range(candles, i)
    n = end_i - start + 1
    return max(acc / max(n, 1), 1e-9)


def _swing_prominence(candles: Sequence[Candle], s: ConfirmedSwing, left: int, right: int) -> float:
    i = s.candle_index
    n = len(candles)
    lo = max(0, i - left)
    hi = min(n - 1, i + right)
    if s.kind == "swing_high":
        neighbor_max = max(candles[j].high for j in range(lo, hi + 1) if j != i)
        return float(candles[i].high) - neighbor_max
    neighbor_min = min(candles[j].low for j in range(lo, hi + 1) if j != i)
    return neighbor_min - float(candles[i].low)


def _tier_from_prominence_ratio(ratio: float) -> ConfidenceTier:
    if ratio >= 2.0:
        return "HIGH"
    if ratio >= 1.2:
        return "MEDIUM"
    return "LOW"


def refine_confirmed_swings(
    swings: Sequence[ConfirmedSwing],
    candles: Sequence[Candle],
    *,
    left: int,
    right: int,
    config: SwingFilterConfig | None = None,
) -> tuple[list[ConfirmedSwing], dict[tuple[int, SwingKind], ConfidenceTier]]:
    """
    Drop weak pivots and enforce spacing between same-kind swings; assign confidence tiers.

    Returns swings sorted by (candle_index, kind order) and a map (candle_index, kind) -> tier.
    """
    cfg = config or SwingFilterConfig()
    if not swings:
        return [], {}
    n = len(candles)

    def prom(s: ConfirmedSwing) -> float:
        return _swing_prominence(candles, s, left, right)

    sorted_swings = sorted(swings, key=lambda s: (s.candle_index, 0 if s.kind == "swing_high" else 1))
    kept: list[ConfirmedSwing] = []
    for s in sorted_swings:
        if s.candle_index < 0 or s.candle_index >= n:
            continue
        if cfg.min_prominence_atr_mult > 0.0:
            atr = _atr_simple(candles, s.candle_index)
            if prom(s) < float(cfg.min_prominence_atr_mult) * atr:
                continue
        kept.append(s)

    def sep_same_kind(kind: SwingKind) -> list[ConfirmedSwing]:
        seq = [s for s in kept if s.kind == kind]
        out: list[ConfirmedSwing] = []
        for s in seq:
            if not out:
                out.append(s)
                continue
            if s.candle_index - out[-1].candle_index < cfg.min_same_kind_separation_bars:
                if prom(s) > prom(out[-1]):
                    out[-1] = s
            else:
                out.append(s)
        return out

    merged = sep_same_kind("swing_high") + sep_same_kind("swing_low")
    merged.sort(key=lambda s: (s.candle_index, 0 if s.kind == "swing_high" else 1))

    tier_map: dict[tuple[int, SwingKind], ConfidenceTier] = {}
    for s in merged:
        atr = _atr_simple(candles, s.candle_index)
        p = prom(s)
        if cfg.min_prominence_atr_mult > 0.0:
            thr = max(float(cfg.min_prominence_atr_mult) * atr, 1e-9)
        else:
            thr = max(0.12 * atr, 1e-9)
        ratio = p / thr
        tier_map[(s.candle_index, s.kind)] = _tier_from_prominence_ratio(ratio)

    return merged, tier_map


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
    instrument: str | None = None,
    left: int = DEFAULT_SWING_LEFT,
    right: int = DEFAULT_SWING_RIGHT,
    swing_filter: SwingFilterConfig | None = None,
    break_config: StructureBreakConfig | None = None,
    liquidity_config: LiquiditySweepConfig | None = None,
) -> dict[str, Any]:
    """Versioned structure DTO for the chart payload (swings, transitions, zones, M15 liquidity)."""
    from backend.app.pulsex.intelligence.structure.tuning_instrument_defaults import (
        build_tuning_diagnostics,
        resolve_instrument_tuning,
    )

    instrument_key = instrument or (candles[-1].instrument if candles else None)
    tuning = resolve_instrument_tuning(instrument_key)
    effective_swing_filter = swing_filter or tuning["swing_filter"]
    effective_break_config = break_config or tuning["bos_config"]
    effective_liquidity_config = liquidity_config or tuning["liquidity_config"]
    raw_swings = detect_confirmed_swings(candles, left=left, right=right)
    swings, swing_tiers = refine_confirmed_swings(
        raw_swings, candles, left=left, right=right, config=effective_swing_filter
    )
    observations = label_swing_sequence(swings)
    for row in observations:
        row["confidence_tier"] = swing_tiers.get((row["candle_index"], row["kind"]), "MEDIUM")
    transitions = detect_structure_transitions(
        candles,
        observations,
        swing_right=right,
        config=effective_break_config,
    )
    zones = merge_overlapping_zones(
        build_structure_zones(candles, observations, swing_right=right),
        max_pivot_index_gap=3,
    )
    liquidity_events = build_liquidity_events(
        candles,
        observations,
        zones,
        swing_right=right,
        config=effective_liquidity_config,
    )
    return {
        "schema": STRUCTURE_BLOCK_SCHEMA,
        "swing_left": left,
        "swing_right": right,
        "tuning_diagnostics": build_tuning_diagnostics(
            instrument_key,
            swing_filter=effective_swing_filter,
            bos_config=effective_break_config,
            liquidity_config=effective_liquidity_config,
            marker_confidence_threshold=int(tuning["marker_confidence_threshold"]),
            marker_dedupe_seconds=float(tuning["marker_dedupe_seconds"]),
        ),
        "observations": observations,
        "transitions": transitions,
        "zones": zones,
        "liquidity_events": liquidity_events,
    }
