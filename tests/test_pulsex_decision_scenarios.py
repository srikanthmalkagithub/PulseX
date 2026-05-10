"""Deterministic decision scenario coverage for Phase 3 diagnostics."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from backend.app.pulsex.decision.decision_engine import DecisionEngine
from backend.app.pulsex.decision.decision_types import DecisionType
from backend.app.pulsex.regime.regime_model import RegimeResult
from backend.app.pulsex.setup.setup_model import SetupResult
from backend.app.pulsex.setup.setup_types import SetupType


def _make_regime(
    ts: datetime,
    *,
    regime: str = "TREND_CONFIRMED",
    direction: str = "BULLISH",
) -> RegimeResult:
    return RegimeResult(
        timestamp=ts,
        instrument="NIFTY",
        regime=regime,
        direction=direction,
        confidence=60,
        scores={"bull_trend": 60, "bear_trend": 10, "chop": 30},
        allowed_behaviors=[],
        blocked_behaviors=[],
        reason="scenario",
        diagnostics={},
    )


def _make_setup(
    ts: datetime,
    *,
    setup_type: SetupType,
    setup_direction: str,
    confidence: int,
    confidence_band: str,
) -> SetupResult:
    return SetupResult(
        timestamp=ts,
        instrument="NIFTY",
        setup_type=setup_type,
        setup_direction=setup_direction,
        confidence=confidence,
        reason="scenario",
        diagnostics={"confidence_band": confidence_band},
    )


def test_bullish_breakout_attempt_watch_buy() -> None:
    engine = DecisionEngine()
    ts = datetime(2026, 4, 24, 9, 15, tzinfo=timezone(timedelta(hours=5, minutes=30)))
    out = engine.evaluate(
        _make_regime(ts, regime="TREND_CONFIRMED", direction="BULLISH"),
        _make_setup(ts, setup_type=SetupType.BREAKOUT_ATTEMPT, setup_direction="BULLISH", confidence=62, confidence_band="MEDIUM"),
    )
    assert out.decision == DecisionType.WATCH_BUY


def test_bearish_breakout_attempt_watch_sell() -> None:
    engine = DecisionEngine()
    ts = datetime(2026, 4, 24, 9, 15, tzinfo=timezone(timedelta(hours=5, minutes=30)))
    out = engine.evaluate(
        _make_regime(ts, regime="TREND_CONFIRMED", direction="BEARISH"),
        _make_setup(ts, setup_type=SetupType.BREAKOUT_ATTEMPT, setup_direction="BEARISH", confidence=62, confidence_band="MEDIUM"),
    )
    assert out.decision == DecisionType.WATCH_SELL


def test_bullish_breakout_confirmed_buy() -> None:
    engine = DecisionEngine()
    ts = datetime(2026, 4, 24, 9, 15, tzinfo=timezone(timedelta(hours=5, minutes=30)))
    out = engine.evaluate(
        _make_regime(ts, regime="TREND_CONFIRMED", direction="BULLISH"),
        _make_setup(ts, setup_type=SetupType.BREAKOUT_CONFIRMED, setup_direction="BULLISH", confidence=82, confidence_band="HIGH"),
    )
    assert out.decision == DecisionType.BUY


def test_bearish_breakout_confirmed_sell() -> None:
    engine = DecisionEngine()
    ts = datetime(2026, 4, 24, 9, 15, tzinfo=timezone(timedelta(hours=5, minutes=30)))
    out = engine.evaluate(
        _make_regime(ts, regime="TREND_CONFIRMED", direction="BEARISH"),
        _make_setup(ts, setup_type=SetupType.BREAKOUT_CONFIRMED, setup_direction="BEARISH", confidence=82, confidence_band="HIGH"),
    )
    assert out.decision == DecisionType.SELL


def test_opening_noise_always_no_trade() -> None:
    engine = DecisionEngine()
    ts = datetime(2026, 4, 24, 9, 15, tzinfo=timezone(timedelta(hours=5, minutes=30)))
    out = engine.evaluate(
        _make_regime(ts, regime="OPENING_NOISE", direction="BULLISH"),
        _make_setup(ts, setup_type=SetupType.BREAKOUT_CONFIRMED, setup_direction="BULLISH", confidence=85, confidence_band="HIGH"),
    )
    assert out.decision == DecisionType.NO_TRADE


def test_contradictory_trend_following_blocked() -> None:
    engine = DecisionEngine()
    ts = datetime(2026, 4, 24, 9, 15, tzinfo=timezone(timedelta(hours=5, minutes=30)))
    out = engine.evaluate(
        _make_regime(ts, regime="TREND_CONFIRMED", direction="BEARISH"),
        _make_setup(ts, setup_type=SetupType.BREAKOUT_ATTEMPT, setup_direction="BULLISH", confidence=65, confidence_band="MEDIUM"),
    )
    assert out.decision == DecisionType.NO_TRADE
    assert out.diagnostics["block_rule_id"] == "CONTRADICTORY_TREND_BLOCK"


def test_low_confidence_returns_no_trade() -> None:
    engine = DecisionEngine()
    ts = datetime(2026, 4, 24, 9, 15, tzinfo=timezone(timedelta(hours=5, minutes=30)))
    out = engine.evaluate(
        _make_regime(ts, regime="TREND_CONFIRMED", direction="BULLISH"),
        _make_setup(ts, setup_type=SetupType.PULLBACK, setup_direction="BULLISH", confidence=45, confidence_band="LOW"),
    )
    assert out.decision == DecisionType.NO_TRADE
    assert out.diagnostics["block_rule_id"] == "LOW_CONFIDENCE_BLOCK"


def test_repeated_buy_downgraded_to_watch_buy() -> None:
    engine = DecisionEngine()
    ts = datetime(2026, 4, 24, 9, 15, tzinfo=timezone(timedelta(hours=5, minutes=30)))
    first = engine.evaluate(
        _make_regime(ts, regime="TREND_CONFIRMED", direction="BULLISH"),
        _make_setup(ts, setup_type=SetupType.BREAKOUT_CONFIRMED, setup_direction="BULLISH", confidence=82, confidence_band="HIGH"),
    )
    second = engine.evaluate(
        _make_regime(ts + timedelta(minutes=1), regime="TREND_CONFIRMED", direction="BULLISH"),
        _make_setup(
            ts + timedelta(minutes=1),
            setup_type=SetupType.BREAKOUT_CONFIRMED,
            setup_direction="BULLISH",
            confidence=83,
            confidence_band="HIGH",
        ),
    )
    assert first.decision == DecisionType.BUY
    assert second.decision == DecisionType.WATCH_BUY


def test_buy_then_immediate_sell_blocked_but_watch_allowed() -> None:
    engine = DecisionEngine()
    ts = datetime(2026, 4, 24, 9, 15, tzinfo=timezone(timedelta(hours=5, minutes=30)))
    buy = engine.evaluate(
        _make_regime(ts, regime="TREND_CONFIRMED", direction="BULLISH"),
        _make_setup(ts, setup_type=SetupType.BREAKOUT_CONFIRMED, setup_direction="BULLISH", confidence=82, confidence_band="HIGH"),
    )
    opposite = engine.evaluate(
        _make_regime(ts + timedelta(minutes=1), regime="TREND_CONFIRMED", direction="BEARISH"),
        _make_setup(
            ts + timedelta(minutes=1),
            setup_type=SetupType.BREAKOUT_CONFIRMED,
            setup_direction="BEARISH",
            confidence=84,
            confidence_band="HIGH",
        ),
    )
    assert buy.decision == DecisionType.BUY
    assert opposite.decision == DecisionType.WATCH_SELL
    assert opposite.diagnostics["opposite_flip_blocked"] is True


def test_reset_state_clears_stability_memory() -> None:
    engine = DecisionEngine()
    ts = datetime(2026, 4, 24, 9, 15, tzinfo=timezone(timedelta(hours=5, minutes=30)))
    engine.evaluate(
        _make_regime(ts, regime="TREND_CONFIRMED", direction="BULLISH"),
        _make_setup(ts, setup_type=SetupType.BREAKOUT_CONFIRMED, setup_direction="BULLISH", confidence=82, confidence_band="HIGH"),
    )
    engine.reset_state()
    out = engine.evaluate(
        _make_regime(ts + timedelta(minutes=1), regime="TREND_CONFIRMED", direction="BEARISH"),
        _make_setup(
            ts + timedelta(minutes=1),
            setup_type=SetupType.BREAKOUT_CONFIRMED,
            setup_direction="BEARISH",
            confidence=84,
            confidence_band="HIGH",
        ),
    )
    assert out.decision == DecisionType.SELL
