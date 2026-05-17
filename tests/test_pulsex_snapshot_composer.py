"""Pure snapshot composer tests (M2, no file I/O)."""

from __future__ import annotations

from datetime import datetime, timezone

import pytest

from backend.app.pulsex.decision.decision_model import DecisionResult
from backend.app.pulsex.decision.decision_types import DecisionType
from backend.app.pulsex.regime.regime_model import RegimeResult
from backend.app.pulsex.schema import SNAPSHOT_SCHEMA_VERSION
from backend.app.pulsex.setup.setup_model import SetupResult
from backend.app.pulsex.setup.setup_types import SetupType
from backend.app.pulsex.snapshots.composer import compose_snapshot
from backend.app.pulsex.intelligence.structure.tuning_instrument_defaults import (
    build_tuning_diagnostics,
    resolve_instrument_tuning,
)


def _sample_regime() -> RegimeResult:
    ts = datetime(2026, 4, 24, 9, 17, tzinfo=timezone.utc)
    return RegimeResult(
        timestamp=ts,
        instrument="NIFTY",
        regime="RANGE",
        direction="NEUTRAL",
        confidence=40,
        scores={"bull_trend": 30, "bear_trend": 25, "chop": 45},
        allowed_behaviors=["range_observation"],
        blocked_behaviors=["trend_confirmation_assumptions"],
        reason="test",
        diagnostics={"candle_count": 3},
    )


def _sample_setup(regime: RegimeResult) -> SetupResult:
    return SetupResult(
        timestamp=regime.timestamp,
        instrument=regime.instrument,
        setup_type=SetupType.PULLBACK,
        setup_direction="BULLISH",
        confidence=55,
        context={"k": 1},
        reason="pullback test",
        diagnostics={"confidence_band": "MEDIUM"},
    )


def _sample_decision(regime: RegimeResult) -> DecisionResult:
    return DecisionResult(
        timestamp=regime.timestamp,
        instrument=regime.instrument,
        decision=DecisionType.WATCH_BUY,
        direction="BULLISH",
        confidence=60,
        reason="watch test",
        diagnostics={"decision_reason_stage": "watch_logic"},
    )


def test_compose_full_matches_legacy_top_level_keys() -> None:
    regime = _sample_regime()
    setup = _sample_setup(regime)
    decision = _sample_decision(regime)
    close = 101.8
    payload = compose_snapshot(
        schema_version=SNAPSHOT_SCHEMA_VERSION,
        regime_result=regime,
        close=close,
        setup_result=setup,
        decision_result=decision,
        profile="full",
    )
    assert payload["schema_version"] == SNAPSHOT_SCHEMA_VERSION
    assert payload["close"] == close
    assert payload["regime"] == "RANGE"
    assert payload["setup"]["setup_type"] == "PULLBACK"
    assert payload["decision"]["decision"] == "WATCH_BUY"
    assert set(payload.keys()) >= {
        "schema_version",
        "timestamp",
        "instrument",
        "close",
        "regime",
        "direction",
        "confidence",
        "scores",
        "reason",
        "diagnostics",
        "setup",
        "decision",
    }


def test_compose_phase1_omits_setup_and_decision() -> None:
    regime = _sample_regime()
    setup = _sample_setup(regime)
    decision = _sample_decision(regime)
    payload = compose_snapshot(
        schema_version=SNAPSHOT_SCHEMA_VERSION,
        regime_result=regime,
        close=100.0,
        setup_result=setup,
        decision_result=decision,
        profile="phase1",
    )
    assert "setup" not in payload
    assert "decision" not in payload
    assert payload["schema_version"] == SNAPSHOT_SCHEMA_VERSION
    assert payload["instrument"] == "NIFTY"
    assert payload["diagnostics"] == {"candle_count": 3}


def test_compose_snapshot_includes_tuning_diagnostics_when_provided() -> None:
    regime = _sample_regime()
    tuning = resolve_instrument_tuning(regime.instrument)
    payload = compose_snapshot(
        schema_version=SNAPSHOT_SCHEMA_VERSION,
        regime_result=regime,
        close=100.0,
        setup_result=_sample_setup(regime),
        decision_result=_sample_decision(regime),
        profile="phase1",
        tuning_diagnostics=build_tuning_diagnostics(
            regime.instrument,
            swing_filter=tuning["swing_filter"],
            bos_config=tuning["bos_config"],
            liquidity_config=tuning["liquidity_config"],
            marker_confidence_threshold=tuning["marker_confidence_threshold"],
            marker_dedupe_seconds=tuning["marker_dedupe_seconds"],
        ),
    )
    assert payload["tuning_diagnostics"]["instrument"] == "NIFTY"
    assert payload["tuning_diagnostics"]["swing_spacing_bars"] == 4
    assert payload["tuning_diagnostics"]["marker_confidence_threshold"] == 44


def test_compose_full_identical_regime_slice_to_phase1() -> None:
    regime = _sample_regime()
    setup = _sample_setup(regime)
    decision = _sample_decision(regime)
    close = 99.5
    full_p = compose_snapshot(
        schema_version=SNAPSHOT_SCHEMA_VERSION,
        regime_result=regime,
        close=close,
        setup_result=setup,
        decision_result=decision,
        profile="full",
    )
    phase1_p = compose_snapshot(
        schema_version=SNAPSHOT_SCHEMA_VERSION,
        regime_result=regime,
        close=close,
        setup_result=setup,
        decision_result=decision,
        profile="phase1",
    )
    for k in (
        "schema_version",
        "timestamp",
        "instrument",
        "close",
        "regime",
        "direction",
        "confidence",
        "scores",
        "reason",
        "diagnostics",
    ):
        assert full_p[k] == phase1_p[k]


def test_compose_unknown_profile_raises() -> None:
    regime = _sample_regime()
    with pytest.raises(ValueError, match="unsupported snapshot profile"):
        compose_snapshot(
            schema_version=SNAPSHOT_SCHEMA_VERSION,
            regime_result=regime,
            close=1.0,
            setup_result=_sample_setup(regime),
            decision_result=_sample_decision(regime),
            profile="invalid",  # type: ignore[arg-type]
        )
