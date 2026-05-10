"""Pure chart markers from decision output (M7–M8); no file I/O."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any, Literal

from backend.app.pulsex.data.candle_model import Candle
from backend.app.pulsex.decision.decision_model import DecisionResult
from backend.app.pulsex.decision.decision_types import DecisionType

MarkerPosition = Literal["aboveBar", "belowBar"]
MarkerShape = Literal["arrowUp", "arrowDown", "circle"]

# M8: rolling marker list on the chart artifact (replay / live steps); does not touch decision state.
DEFAULT_CHART_MARKER_HISTORY_MAX = 100


def _marker_dict(
    *,
    time_iso: str,
    position: MarkerPosition,
    shape: MarkerShape,
    label: str,
    decision_type: str,
    confidence: int,
    reason: str,
) -> dict[str, Any]:
    return {
        "time": time_iso,
        "position": position,
        "shape": shape,
        "label": label,
        "decision_type": decision_type,
        "confidence": confidence,
        "reason": reason,
        "evidence": [],
    }


def build_decision_chart_markers(
    candles: Sequence[Candle],
    decision_result: DecisionResult | None,
) -> list[dict[str, Any]]:
    """
    At most one marker on the latest sealed candle (current step only; no history stack).

    NO_TRADE → []. Unknown decision values → [].
    """
    if not candles or decision_result is None:
        return []

    decision = decision_result.decision
    if decision == DecisionType.NO_TRADE:
        return []

    time_iso = candles[-1].timestamp.isoformat()
    conf = int(decision_result.confidence)
    reason = decision_result.reason

    if decision == DecisionType.BUY:
        return [
            _marker_dict(
                time_iso=time_iso,
                position="belowBar",
                shape="arrowUp",
                label="BUY",
                decision_type=DecisionType.BUY.value,
                confidence=conf,
                reason=reason,
            )
        ]
    if decision == DecisionType.SELL:
        return [
            _marker_dict(
                time_iso=time_iso,
                position="aboveBar",
                shape="arrowDown",
                label="SELL",
                decision_type=DecisionType.SELL.value,
                confidence=conf,
                reason=reason,
            )
        ]
    if decision == DecisionType.WATCH_BUY:
        return [
            _marker_dict(
                time_iso=time_iso,
                position="belowBar",
                shape="circle",
                label="WATCH_BUY",
                decision_type=DecisionType.WATCH_BUY.value,
                confidence=conf,
                reason=reason,
            )
        ]
    if decision == DecisionType.WATCH_SELL:
        return [
            _marker_dict(
                time_iso=time_iso,
                position="aboveBar",
                shape="circle",
                label="WATCH_SELL",
                decision_type=DecisionType.WATCH_SELL.value,
                confidence=conf,
                reason=reason,
            )
        ]
    return []


def chart_marker_identity(marker: dict[str, Any]) -> tuple[str, str]:
    """Key for duplicate suppression: ISO time + decision_type string."""
    return (str(marker["time"]), str(marker["decision_type"]))


def accumulate_chart_marker_history(
    prior: Sequence[dict[str, Any]],
    step_markers: Sequence[dict[str, Any]],
    *,
    max_markers: int = DEFAULT_CHART_MARKER_HISTORY_MAX,
) -> list[dict[str, Any]]:
    """
    Append markers from the current pipeline step without mutating decision engines.

    - Skips NO_TRADE implicitly (``step_markers`` is empty from ``build_decision_chart_markers``).
    - Drops duplicates when (time, decision_type) already exists in ``prior``.
    - Keeps chronological insertion order; trims from the front when longer than ``max_markers``.
    """
    if max_markers < 1:
        raise ValueError("max_markers must be >= 1")
    seen: set[tuple[str, str]] = {chart_marker_identity(m) for m in prior}
    out: list[dict[str, Any]] = [dict(m) for m in prior]
    for m in step_markers:
        key = chart_marker_identity(m)
        if key in seen:
            continue
        seen.add(key)
        out.append(dict(m))
    if len(out) > max_markers:
        out = out[-max_markers:]
    return out
