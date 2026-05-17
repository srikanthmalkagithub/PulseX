"""
Liquidity sweep observations from confirmed swings and M13 zones (M15).

Pure, deterministic, no lookahead: a sweep on bar ``t`` may reference only levels whose
swing/zone is confirmed **before** ``t`` (first eligible bar index is
``pivot_candle_index + swing_right + 1``).

Sweeps are **observations**, not trade signals.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any, Literal

from backend.app.pulsex.data.candle_model import Candle

LiquiditySource = Literal["swing", "zone"]


@dataclass(frozen=True)
class LiquiditySweepConfig:
    """Minimum wick penetration *past* the swept level (price units). Default 0 = any strict break."""

    min_penetration: float = 0.0
    max_chop_narrow_bars: int = 999
    """If the run ends with this many consecutive narrow-range bars before ``t``, suppress sweeps on ``t``."""
    narrow_range_atr_fraction: float = 0.35
    """Bar range below this * ATR counts as *narrow* for chop detection."""


def _zone_pivot_candle_index(zone: dict[str, Any]) -> int | None:
    zid = zone.get("zone_id")
    if not isinstance(zid, str):
        return None
    parts = zid.split("-")
    if len(parts) < 3:
        return None
    try:
        if len(parts) >= 4 and parts[1] == "merged":
            return int(parts[2])
        return int(parts[1])
    except ValueError:
        return None


def _first_eligible_sweep_bar(pivot_ci: int, swing_right: int) -> int:
    return pivot_ci + swing_right + 1


def _emit_source(sources: list[LiquiditySource]) -> LiquiditySource:
    if "zone" in sources:
        return "zone"
    return "swing"


def _build_bullish_candidates(
    candles: Sequence[Candle],
    observations: Sequence[dict[str, Any]],
    zones: Sequence[dict[str, Any]],
    swing_right: int,
) -> dict[int, dict[str, Any]]:
    n = len(candles)
    out: dict[int, dict[str, Any]] = {}
    for obs in observations:
        if obs.get("kind") != "swing_low":
            continue
        ci = obs.get("candle_index")
        if not isinstance(ci, int) or ci < 0 or ci >= n:
            continue
        st = obs.get("time")
        if not isinstance(st, str) or not st:
            continue
        price = obs.get("price")
        if isinstance(price, bool) or not isinstance(price, (int, float)):
            continue
        first_t = _first_eligible_sweep_bar(ci, swing_right)
        if first_t >= n:
            continue
        level = float(price)
        out[ci] = {"level": level, "source_time": st, "first_t": first_t, "sources": ["swing"]}

    for z in zones:
        if z.get("type") != "demand":
            continue
        ci = _zone_pivot_candle_index(z)
        if ci is None or ci < 0 or ci >= n:
            continue
        zlow = z.get("low")
        if isinstance(zlow, bool) or not isinstance(zlow, (int, float)):
            continue
        st = z.get("start_time")
        if not isinstance(st, str) or not st:
            continue
        first_t = _first_eligible_sweep_bar(ci, swing_right)
        if first_t >= n:
            continue
        level = float(zlow)
        if ci in out:
            out[ci]["sources"].append("zone")
            out[ci]["level"] = level
        else:
            out[ci] = {"level": level, "source_time": st, "first_t": first_t, "sources": ["zone"]}
    return out


def _build_bearish_candidates(
    candles: Sequence[Candle],
    observations: Sequence[dict[str, Any]],
    zones: Sequence[dict[str, Any]],
    swing_right: int,
) -> dict[int, dict[str, Any]]:
    n = len(candles)
    out: dict[int, dict[str, Any]] = {}
    for obs in observations:
        if obs.get("kind") != "swing_high":
            continue
        ci = obs.get("candle_index")
        if not isinstance(ci, int) or ci < 0 or ci >= n:
            continue
        st = obs.get("time")
        if not isinstance(st, str) or not st:
            continue
        price = obs.get("price")
        if isinstance(price, bool) or not isinstance(price, (int, float)):
            continue
        first_t = _first_eligible_sweep_bar(ci, swing_right)
        if first_t >= n:
            continue
        level = float(price)
        out[ci] = {"level": level, "source_time": st, "first_t": first_t, "sources": ["swing"]}

    for z in zones:
        if z.get("type") != "supply":
            continue
        ci = _zone_pivot_candle_index(z)
        if ci is None or ci < 0 or ci >= n:
            continue
        zhigh = z.get("high")
        if isinstance(zhigh, bool) or not isinstance(zhigh, (int, float)):
            continue
        st = z.get("start_time")
        if not isinstance(st, str) or not st:
            continue
        first_t = _first_eligible_sweep_bar(ci, swing_right)
        if first_t >= n:
            continue
        level = float(zhigh)
        if ci in out:
            out[ci]["sources"].append("zone")
            out[ci]["level"] = level
        else:
            out[ci] = {"level": level, "source_time": st, "first_t": first_t, "sources": ["zone"]}
    return out


def _liquidity_bar_tr(candles: Sequence[Candle], i: int) -> float:
    c = candles[i]
    prev_close = candles[i - 1].close if i > 0 else c.open
    return max(c.high - c.low, abs(c.high - prev_close), abs(c.low - prev_close))


def _liquidity_atr(candles: Sequence[Candle], end_i: int, length: int = 14) -> float:
    start = max(0, end_i - length + 1)
    acc = 0.0
    for i in range(start, end_i + 1):
        acc += _liquidity_bar_tr(candles, i)
    span = end_i - start + 1
    return max(acc / max(span, 1), 1e-9)


def _consecutive_narrow_run_before(candles: Sequence[Candle], t: int, cfg: LiquiditySweepConfig) -> int:
    if t <= 0:
        return 0
    count = 0
    for i in range(t - 1, -1, -1):
        atr = _liquidity_atr(candles, i)
        rng = candles[i].high - candles[i].low
        if rng >= float(cfg.narrow_range_atr_fraction) * atr:
            break
        count += 1
    return count


def _sweep_tier_and_score(
    *, direction: str, candle: Candle, level: float, mp: float, atr: float
) -> tuple[Literal["LOW", "MEDIUM", "HIGH"], float]:
    if direction == "bullish":
        pen = max(0.0, level - candle.low - mp)
        reclaim = max(0.0, candle.close - level)
    else:
        pen = max(0.0, candle.high - level - mp)
        reclaim = max(0.0, level - candle.close)
    pen_u = pen / max(atr, 1e-9)
    rec_u = reclaim / max(atr, 1e-9)
    score = min(100.0, 35.0 + 22.0 * min(pen_u, 4.0) + 18.0 * min(rec_u, 4.0))
    if score >= 78.0:
        return "HIGH", score
    if score >= 55.0:
        return "MEDIUM", score
    return "LOW", score


def _continuation_body_skip_bullish(c: Candle, level: float) -> bool:
    """Strong bullish continuation bar: open/close both above level with dominant body (often not a clean sweep)."""
    if c.open <= level or c.close <= level:
        return False
    rng = c.high - c.low
    if rng <= 0:
        return False
    body = abs(c.close - c.open)
    return body / rng >= 0.72


def _continuation_body_skip_bearish(c: Candle, level: float) -> bool:
    if c.open >= level or c.close >= level:
        return False
    rng = c.high - c.low
    if rng <= 0:
        return False
    body = abs(c.close - c.open)
    return body / rng >= 0.72


def build_liquidity_events(
    candles: Sequence[Candle],
    observations: Sequence[dict[str, Any]],
    zones: Sequence[dict[str, Any]],
    *,
    swing_right: int,
    config: LiquiditySweepConfig | None = None,
) -> list[dict[str, Any]]:
    """
    Detect bullish/bearish liquidity sweeps using wick + reclaim rules.

    Bullish: ``low`` penetrates below the level by more than ``min_penetration``,
    and ``close`` finishes strictly above the level.

    Bearish: ``high`` penetrates above the level by more than ``min_penetration``,
    and ``close`` finishes strictly below the level.
    """
    cfg = config or LiquiditySweepConfig()
    mp = float(cfg.min_penetration)
    if mp < 0:
        raise ValueError("min_penetration must be non-negative")

    n = len(candles)
    if n == 0 or swing_right < 0:
        return []

    bullish = _build_bullish_candidates(candles, observations, zones, swing_right)
    bearish = _build_bearish_candidates(candles, observations, zones, swing_right)

    choppy_bar = [False] * n
    for t in range(n):
        if _consecutive_narrow_run_before(candles, t, cfg) >= cfg.max_chop_narrow_bars:
            choppy_bar[t] = True

    events: list[dict[str, Any]] = []

    for ci in sorted(bullish.keys()):
        meta = bullish[ci]
        first_t = int(meta["first_t"])
        level = float(meta["level"])
        for t in range(first_t, n):
            if choppy_bar[t]:
                continue
            c = candles[t]
            if (level - c.low) <= mp:
                continue
            if not (c.close > level):
                continue
            if _continuation_body_skip_bullish(c, level):
                continue
            atr = _liquidity_atr(candles, t)
            tier, score = _sweep_tier_and_score(direction="bullish", candle=c, level=level, mp=mp, atr=atr)
            src = _emit_source(meta["sources"])
            ev = [
                f"pivot_candle_index={ci}",
                f"min_penetration={mp}",
                "wick_past_level",
                "close_reclaimed_past_level",
                f"merged_sources={','.join(meta['sources'])}",
                f"confidence_tier={tier}",
            ]
            events.append(
                {
                    "time": c.timestamp.isoformat(),
                    "type": "liquidity_sweep",
                    "direction": "bullish",
                    "swept_level": level,
                    "source": src,
                    "source_time": meta["source_time"],
                    "confidence": float(score),
                    "confidence_tier": tier,
                    "evidence": ev,
                }
            )
            break

    for ci in sorted(bearish.keys()):
        meta = bearish[ci]
        first_t = int(meta["first_t"])
        level = float(meta["level"])
        for t in range(first_t, n):
            if choppy_bar[t]:
                continue
            c = candles[t]
            if (c.high - level) <= mp:
                continue
            if not (c.close < level):
                continue
            if _continuation_body_skip_bearish(c, level):
                continue
            atr = _liquidity_atr(candles, t)
            tier, score = _sweep_tier_and_score(direction="bearish", candle=c, level=level, mp=mp, atr=atr)
            src = _emit_source(meta["sources"])
            ev = [
                f"pivot_candle_index={ci}",
                f"min_penetration={mp}",
                "wick_past_level",
                "close_reclaimed_past_level",
                f"merged_sources={','.join(meta['sources'])}",
                f"confidence_tier={tier}",
            ]
            events.append(
                {
                    "time": c.timestamp.isoformat(),
                    "type": "liquidity_sweep",
                    "direction": "bearish",
                    "swept_level": level,
                    "source": src,
                    "source_time": meta["source_time"],
                    "confidence": float(score),
                    "confidence_tier": tier,
                    "evidence": ev,
                }
            )
            break

    events.sort(key=lambda e: (e["time"], e["direction"], e["swept_level"]))
    return events
