"""Pure snapshot JSON composition (no file I/O)."""

from __future__ import annotations

from typing import Any, Literal

from backend.app.pulsex.decision.decision_model import DecisionResult
from backend.app.pulsex.regime.regime_model import RegimeResult
from backend.app.pulsex.setup.setup_model import SetupResult

SnapshotProfile = Literal["full", "phase1"]


def _setup_block(setup_result: SetupResult) -> dict[str, Any]:
    return {
        "timestamp": setup_result.timestamp.isoformat(),
        "instrument": setup_result.instrument,
        "setup_type": setup_result.setup_type.value,
        "setup_direction": setup_result.setup_direction,
        "confidence": setup_result.confidence,
        "context": setup_result.context,
        "reason": setup_result.reason,
        "diagnostics": setup_result.diagnostics,
    }


def _decision_block(decision_result: DecisionResult) -> dict[str, Any]:
    return {
        "timestamp": decision_result.timestamp.isoformat(),
        "instrument": decision_result.instrument,
        "decision": decision_result.decision.value,
        "direction": decision_result.direction,
        "confidence": decision_result.confidence,
        "reason": decision_result.reason,
        "diagnostics": decision_result.diagnostics,
    }


def _regime_core(*, schema_version: str, regime_result: RegimeResult, close: float) -> dict[str, Any]:
    return {
        "schema_version": schema_version,
        "timestamp": regime_result.timestamp.isoformat(),
        "instrument": regime_result.instrument,
        "close": close,
        "regime": regime_result.regime,
        "direction": regime_result.direction,
        "confidence": regime_result.confidence,
        "scores": regime_result.scores,
        "reason": regime_result.reason,
        "diagnostics": regime_result.diagnostics,
    }


def compose_snapshot(
    *,
    schema_version: str,
    regime_result: RegimeResult,
    close: float,
    setup_result: SetupResult,
    decision_result: DecisionResult,
    profile: SnapshotProfile = "full",
    tuning_diagnostics: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """
    Build the snapshot dict for a given profile.

    Callers that need stable decision/setup engine state should still evaluate
    those engines before composing; this function only selects serialized shape.
    """
    base = _regime_core(schema_version=schema_version, regime_result=regime_result, close=close)
    if tuning_diagnostics is not None:
        base["tuning_diagnostics"] = dict(tuning_diagnostics)
    if profile == "phase1":
        return base
    if profile == "full":
        return {
            **base,
            "setup": _setup_block(setup_result),
            "decision": _decision_block(decision_result),
        }
    raise ValueError(f"unsupported snapshot profile: {profile!r}")
