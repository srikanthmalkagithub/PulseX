"""Pure chart markers from decision output (M7–M8); no file I/O."""

from __future__ import annotations

from collections.abc import Sequence
from datetime import datetime
from typing import Any, Literal

from backend.app.pulsex.data.candle_model import Candle
from backend.app.pulsex.decision.decision_model import DecisionResult
from backend.app.pulsex.decision.decision_types import DecisionType

MarkerPosition = Literal["aboveBar", "belowBar"]
MarkerShape = Literal["arrowUp", "arrowDown", "circle"]
MarkerConfidenceTier = Literal["LOW", "MEDIUM", "HIGH"]

# M8: rolling marker list on the chart artifact (replay / live steps); does not touch decision state.
DEFAULT_CHART_MARKER_HISTORY_MAX = 100

MIN_DECISION_MARKER_CONFIDENCE = 42


def _marker_confidence_tier(decision_result: DecisionResult) -> MarkerConfidenceTier:
    band = str(decision_result.diagnostics.get("confidence_band", "")).upper()
    if band in ("HIGH", "MEDIUM", "LOW"):
        return band  # type: ignore[return-value]
    c = int(decision_result.confidence)
    if c >= 75:
        return "HIGH"
    if c >= 50:
        return "MEDIUM"
    return "LOW"


def _marker_dict(
    *,
    time_iso: str,
    position: MarkerPosition,
    shape: MarkerShape,
    label: str,
    decision_type: str,
    confidence: int,
    confidence_tier: MarkerConfidenceTier,
    reason: str,
) -> dict[str, Any]:
    return {
        "time": time_iso,
        "position": position,
        "shape": shape,
        "label": label,
        "decision_type": decision_type,
        "confidence": confidence,
        "confidence_tier": confidence_tier,
        "reason": reason,
        "evidence": [],
    }


def build_decision_chart_markers(
    candles: Sequence[Candle],
    decision_result: DecisionResult | None,
    *,
    min_confidence: int = MIN_DECISION_MARKER_CONFIDENCE,
) -> list[dict[str, Any]]:
    """
    At most one marker on the latest sealed candle (current step only; no history stack).

    NO_TRADE → []. Unknown decision values → [].
    """
    if not candles or decision_result is None:
        return []

    if int(decision_result.confidence) < int(min_confidence):
        return []

    decision = decision_result.decision
    if decision == DecisionType.NO_TRADE:
        return []

    time_iso = candles[-1].timestamp.isoformat()
    conf = int(decision_result.confidence)
    reason = decision_result.reason
    tier = _marker_confidence_tier(decision_result)

    if decision == DecisionType.BUY:
        return [
            _marker_dict(
                time_iso=time_iso,
                position="belowBar",
                shape="arrowUp",
                label="BUY",
                decision_type=DecisionType.BUY.value,
                confidence=conf,
                confidence_tier=tier,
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
                confidence_tier=tier,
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
                confidence_tier=tier,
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
                confidence_tier=tier,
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
    min_seconds_between_same_decision: float = 0.0,
) -> list[dict[str, Any]]:
    """
    Append markers from the current pipeline step without mutating decision engines.

    - Skips NO_TRADE implicitly (``step_markers`` is empty from ``build_decision_chart_markers``).
    - Drops duplicates when (time, decision_type) already exists in ``prior``.
    - When ``min_seconds_between_same_decision`` > 0, skips appending if the last marker shares the
      same ``decision_type`` and the timestamp delta is smaller than the threshold (M22).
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
        if min_seconds_between_same_decision > 0.0 and out:
            last = out[-1]
            if str(last.get("decision_type")) == str(m.get("decision_type")):
                try:
                    t0 = datetime.fromisoformat(str(last["time"]).replace("Z", "+00:00"))
                    t1 = datetime.fromisoformat(str(m["time"]).replace("Z", "+00:00"))
                    if abs((t1 - t0).total_seconds()) < min_seconds_between_same_decision:
                        continue
                except ValueError:
                    pass
        seen.add(key)
        out.append(dict(m))
    if len(out) > max_markers:
        out = out[-max_markers:]
    return out
