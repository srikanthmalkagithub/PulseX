"""
BOS (Break of Structure) and CHoCH (Change of Character) from confirmed swings only (M11).

Uses the same confirmation lag as swing pivots: an observation at ``candle_index`` is
knowable at bar ``t`` only when ``candle_index + swing_right <= t``.

Close-only breaks: wick beyond level without close beyond does not count.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any, Literal

from backend.app.pulsex.data.candle_model import Candle

Regime = Literal["bull", "bear"]

TransitionType = Literal["BOS", "CHOCH"]
TransitionDirection = Literal["bullish", "bearish"]


@dataclass(frozen=True)
class StructureBreakConfig:
    """Minimum additional distance beyond the swing level (close must strictly beat level by this)."""

    min_close_beyond: float = 0.0


def _visible_observations(
    observations: Sequence[dict[str, Any]],
    *,
    bar_index: int,
    swing_right: int,
) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for o in observations:
        ci = o.get("candle_index")
        if not isinstance(ci, int):
            continue
        if ci + swing_right <= bar_index:
            out.append(o)
    return out


def _last_swing(observations: Sequence[dict[str, Any]], kind: str) -> dict[str, Any] | None:
    best: dict[str, Any] | None = None
    best_i = -1
    for o in observations:
        if o.get("kind") != kind:
            continue
        ci = o.get("candle_index")
        if not isinstance(ci, int):
            continue
        if ci > best_i:
            best_i = ci
            best = o
    return best


def _swing_bias(visible: Sequence[dict[str, Any]]) -> Regime | None:
    """Infer bullish/bearish bias from latest labeled swings (HH/HL vs LH/LL)."""
    highs = [o for o in visible if o.get("kind") == "swing_high"]
    lows = [o for o in visible if o.get("kind") == "swing_low"]
    if not highs or not lows:
        return None
    lh, ll = highs[-1], lows[-1]
    hlab, llab = lh.get("label"), ll.get("label")
    if hlab == "HH" and llab == "HL":
        return "bull"
    if hlab == "LH" and llab == "LL":
        return "bear"
    if hlab == "HH":
        return "bull"
    if hlab == "LH":
        return "bear"
    if llab == "HL":
        return "bull"
    if llab == "LL":
        return "bear"
    return None


def _transition_row(
    *,
    time_iso: str,
    transition_type: TransitionType,
    direction: TransitionDirection,
    broken_level: float,
    source_swing_time: str,
    evidence: list[str],
) -> dict[str, Any]:
    return {
        "time": time_iso,
        "type": transition_type,
        "direction": direction,
        "broken_level": float(broken_level),
        "source_swing_time": source_swing_time,
        "confidence": 100,
        "evidence": evidence,
    }


def detect_structure_transitions(
    candles: Sequence[Candle],
    observations: Sequence[dict[str, Any]],
    swing_right: int,
    config: StructureBreakConfig | None = None,
) -> list[dict[str, Any]]:
    """
    Bar walk using only closes and swings knowable at each bar (no lookahead).

    - **BOS:** continuation — break in the direction of ``running`` regime.
    - **CHoCH:** first opposing close break vs ``running``; updates ``running``.

    De-duplication: at most one bullish break per ``last_swing_high.candle_index`` and
    one bearish break per ``last_swing_low.candle_index`` until that reference changes.
    """
    cfg = config or StructureBreakConfig()
    n = len(candles)
    if n == 0 or swing_right < 0:
        return []

    running: Regime | None = None
    transitions: list[dict[str, Any]] = []
    seen_bull_src: int | None = None
    seen_bear_src: int | None = None

    for t in range(n):
        visible = _visible_observations(observations, bar_index=t, swing_right=swing_right)
        if running is None:
            bias = _swing_bias(visible)
            if bias is not None:
                running = bias

        last_h = _last_swing(visible, "swing_high")
        last_l = _last_swing(visible, "swing_low")
        close_px = candles[t].close
        time_iso = candles[t].timestamp.isoformat()

        bullish = (
            last_h is not None
            and close_px > float(last_h["price"]) + cfg.min_close_beyond
            and seen_bull_src != int(last_h["candle_index"])
        )
        bearish = (
            last_l is not None
            and close_px < float(last_l["price"]) - cfg.min_close_beyond
            and seen_bear_src != int(last_l["candle_index"])
        )

        if bullish and last_h is not None:
            src_i = int(last_h["candle_index"])
            if running == "bull":
                ttype: TransitionType = "BOS"
                evidence = ["close_above_last_swing_high", "running_regime=bull", "continuation"]
            else:
                ttype = "CHOCH"
                evidence = ["close_above_last_swing_high", f"running_regime={running}", "opposing_break"]
                running = "bull"
            transitions.append(
                _transition_row(
                    time_iso=time_iso,
                    transition_type=ttype,
                    direction="bullish",
                    broken_level=float(last_h["price"]),
                    source_swing_time=str(last_h["time"]),
                    evidence=evidence,
                )
            )
            seen_bull_src = src_i
        elif bearish and last_l is not None:
            src_i = int(last_l["candle_index"])
            if running == "bear":
                ttype2: TransitionType = "BOS"
                evidence2 = ["close_below_last_swing_low", "running_regime=bear", "continuation"]
            else:
                ttype2 = "CHOCH"
                evidence2 = ["close_below_last_swing_low", f"running_regime={running}", "opposing_break"]
                running = "bear"
            transitions.append(
                _transition_row(
                    time_iso=time_iso,
                    transition_type=ttype2,
                    direction="bearish",
                    broken_level=float(last_l["price"]),
                    source_swing_time=str(last_l["time"]),
                    evidence=evidence2,
                )
            )
            seen_bear_src = src_i

    return transitions
