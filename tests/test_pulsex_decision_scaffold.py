"""Tests for Phase 3 decision-engine scaffold."""

from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

from backend.app.pulsex.decision.decision_engine import DecisionEngine
from backend.app.pulsex.decision.decision_types import DecisionType
from backend.app.pulsex.regime.regime_model import RegimeResult
from backend.app.pulsex.services.pulsex_replay_service import PulseXReplayService
from backend.app.pulsex.setup.setup_model import SetupResult
from backend.app.pulsex.setup.setup_types import SetupType

TEST_TMP_DIR = Path("logs/test_tmp")


def _make_regime(
    base_time: datetime,
    *,
    regime: str = "TREND_EMERGING",
    direction: str = "BULLISH",
) -> RegimeResult:
    return RegimeResult(
        timestamp=base_time,
        instrument="NIFTY",
        regime=regime,
        direction=direction,
        confidence=60,
        scores={"bull_trend": 60, "bear_trend": 10, "chop": 30},
        allowed_behaviors=[],
        blocked_behaviors=[],
        reason="placeholder",
        diagnostics={},
    )


def _make_setup(
    base_time: datetime,
    *,
    setup_type: SetupType,
    setup_direction: str,
    confidence: int,
    confidence_band: str = "MEDIUM",
) -> SetupResult:
    return SetupResult(
        timestamp=base_time,
        instrument="NIFTY",
        setup_type=setup_type,
        setup_direction=setup_direction,
        confidence=confidence,
        reason="placeholder setup",
        diagnostics={"confidence_band": confidence_band},
    )


def test_decision_engine_returns_watch_buy_for_valid_bullish_setup() -> None:
    """Bullish watchable non-confirm setup with confidence >=50 should emit WATCH_BUY."""
    base_time = datetime(2026, 4, 24, 9, 15, tzinfo=timezone(timedelta(hours=5, minutes=30)))
    regime_result = _make_regime(base_time, regime="TREND_CONFIRMED", direction="BULLISH")
    setup_result = _make_setup(
        base_time,
        setup_type=SetupType.BREAKOUT_ATTEMPT,
        setup_direction="BULLISH",
        confidence=65,
        confidence_band="MEDIUM",
    )

    decision = DecisionEngine().evaluate(regime_result=regime_result, setup_result=setup_result)
    assert decision.decision == DecisionType.WATCH_BUY
    assert decision.direction == "BULLISH"
    assert decision.confidence == 65
    assert "Watching bullish setup" in decision.reason
    assert decision.diagnostics["decision_reason_stage"] == "watch_logic"
    assert decision.diagnostics["watch_logic_enabled"] is True


def test_decision_engine_returns_watch_sell_for_valid_bearish_setup() -> None:
    """Bearish watchable non-confirm setup with confidence >=50 should emit WATCH_SELL."""
    base_time = datetime(2026, 4, 24, 9, 15, tzinfo=timezone(timedelta(hours=5, minutes=30)))
    regime_result = _make_regime(base_time, regime="TREND_CONFIRMED", direction="BEARISH")
    setup_result = _make_setup(
        base_time,
        setup_type=SetupType.PULLBACK,
        setup_direction="BEARISH",
        confidence=67,
        confidence_band="MEDIUM",
    )

    decision = DecisionEngine().evaluate(regime_result=regime_result, setup_result=setup_result)
    assert decision.decision == DecisionType.WATCH_SELL
    assert decision.direction == "BEARISH"
    assert decision.confidence == 67
    assert "Watching bearish setup" in decision.reason


def test_setup_confidence_below_threshold_returns_no_trade() -> None:
    """Setup confidence below 50 should not emit watch."""
    base_time = datetime(2026, 4, 24, 9, 15, tzinfo=timezone(timedelta(hours=5, minutes=30)))
    regime_result = _make_regime(base_time, regime="TREND_EMERGING", direction="BULLISH")
    setup_result = _make_setup(
        base_time,
        setup_type=SetupType.BREAKOUT_ATTEMPT,
        setup_direction="BULLISH",
        confidence=49,
        confidence_band="MEDIUM",
    )
    decision = DecisionEngine().evaluate(regime_result=regime_result, setup_result=setup_result)
    assert decision.decision == DecisionType.NO_TRADE
    assert decision.reason == "No actionable watch context"


def test_opening_noise_blocks_watch_decisions() -> None:
    """OPENING_NOISE regime should always return NO_TRADE."""
    base_time = datetime(2026, 4, 24, 9, 15, tzinfo=timezone(timedelta(hours=5, minutes=30)))
    regime_result = _make_regime(base_time, regime="OPENING_NOISE", direction="BULLISH")
    setup_result = _make_setup(
        base_time,
        setup_type=SetupType.LIQUIDITY_SWEEP,
        setup_direction="BULLISH",
        confidence=70,
        confidence_band="HIGH",
    )
    decision = DecisionEngine().evaluate(regime_result=regime_result, setup_result=setup_result)
    assert decision.decision == DecisionType.NO_TRADE
    assert decision.diagnostics["block_rule_id"] == "OPENING_NOISE_BLOCK"


def test_bullish_breakout_attempt_against_bearish_regime_is_blocked() -> None:
    """Bullish attempt should be blocked when regime is bearish."""
    base_time = datetime(2026, 4, 24, 9, 15, tzinfo=timezone(timedelta(hours=5, minutes=30)))
    regime_result = _make_regime(base_time, regime="TREND_CONFIRMED", direction="BEARISH")
    setup_result = _make_setup(
        base_time,
        setup_type=SetupType.BREAKOUT_ATTEMPT,
        setup_direction="BULLISH",
        confidence=61,
    )
    decision = DecisionEngine().evaluate(regime_result=regime_result, setup_result=setup_result)
    assert decision.decision == DecisionType.NO_TRADE
    assert decision.diagnostics["block_rule_id"] == "CONTRADICTORY_TREND_BLOCK"


def test_bearish_pullback_against_bullish_regime_is_blocked() -> None:
    """Bearish pullback should be blocked when regime is bullish."""
    base_time = datetime(2026, 4, 24, 9, 15, tzinfo=timezone(timedelta(hours=5, minutes=30)))
    regime_result = _make_regime(base_time, regime="TREND_CONFIRMED", direction="BULLISH")
    setup_result = _make_setup(
        base_time,
        setup_type=SetupType.PULLBACK,
        setup_direction="BEARISH",
        confidence=65,
    )
    decision = DecisionEngine().evaluate(regime_result=regime_result, setup_result=setup_result)
    assert decision.decision == DecisionType.NO_TRADE
    assert decision.diagnostics["block_rule_id"] == "CONTRADICTORY_TREND_BLOCK"


def test_bullish_liquidity_sweep_against_bearish_regime_is_allowed() -> None:
    """Reversal-context setups should be allowed against regime direction."""
    base_time = datetime(2026, 4, 24, 9, 15, tzinfo=timezone(timedelta(hours=5, minutes=30)))
    regime_result = _make_regime(base_time, regime="TREND_CONFIRMED", direction="BEARISH")
    setup_result = _make_setup(
        base_time,
        setup_type=SetupType.LIQUIDITY_SWEEP,
        setup_direction="BULLISH",
        confidence=70,
        confidence_band="HIGH",
    )
    decision = DecisionEngine().evaluate(regime_result=regime_result, setup_result=setup_result)
    assert decision.decision == DecisionType.WATCH_BUY
    assert decision.diagnostics["allowed_reversal_context"] is True


def test_breakout_confirmed_high_confidence_bullish_regime_returns_buy() -> None:
    """Bullish breakout confirmed in bullish regime should emit BUY."""
    base_time = datetime(2026, 4, 24, 9, 15, tzinfo=timezone(timedelta(hours=5, minutes=30)))
    decision = DecisionEngine().evaluate(
        regime_result=_make_regime(base_time, regime="TREND_CONFIRMED", direction="BULLISH"),
        setup_result=_make_setup(
            base_time,
            setup_type=SetupType.BREAKOUT_CONFIRMED,
            setup_direction="BULLISH",
            confidence=82,
            confidence_band="HIGH",
        ),
    )
    assert decision.decision == DecisionType.BUY
    assert decision.direction == "BULLISH"
    assert decision.confidence <= 90


def test_breakout_confirmed_high_confidence_bearish_regime_returns_sell() -> None:
    """Bearish breakout confirmed in bearish regime should emit SELL."""
    base_time = datetime(2026, 4, 24, 9, 15, tzinfo=timezone(timedelta(hours=5, minutes=30)))
    decision = DecisionEngine().evaluate(
        regime_result=_make_regime(base_time, regime="TREND_CONFIRMED", direction="BEARISH"),
        setup_result=_make_setup(
            base_time,
            setup_type=SetupType.BREAKOUT_CONFIRMED,
            setup_direction="BEARISH",
            confidence=84,
            confidence_band="HIGH",
        ),
    )
    assert decision.decision == DecisionType.SELL
    assert decision.direction == "BEARISH"
    assert decision.confidence <= 90


def test_breakout_attempt_high_confidence_remains_watch_not_buy_sell() -> None:
    """BREAKOUT_ATTEMPT must never emit BUY/SELL."""
    base_time = datetime(2026, 4, 24, 9, 15, tzinfo=timezone(timedelta(hours=5, minutes=30)))
    decision = DecisionEngine().evaluate(
        regime_result=_make_regime(base_time, regime="TREND_CONFIRMED", direction="BULLISH"),
        setup_result=_make_setup(
            base_time,
            setup_type=SetupType.BREAKOUT_ATTEMPT,
            setup_direction="BULLISH",
            confidence=78,
            confidence_band="HIGH",
        ),
    )
    assert decision.decision == DecisionType.WATCH_BUY


def test_pullback_high_confidence_remains_watch_not_buy_sell() -> None:
    """PULLBACK must never emit BUY/SELL."""
    base_time = datetime(2026, 4, 24, 9, 15, tzinfo=timezone(timedelta(hours=5, minutes=30)))
    decision = DecisionEngine().evaluate(
        regime_result=_make_regime(base_time, regime="TREND_CONFIRMED", direction="BEARISH"),
        setup_result=_make_setup(
            base_time,
            setup_type=SetupType.PULLBACK,
            setup_direction="BEARISH",
            confidence=75,
            confidence_band="HIGH",
        ),
    )
    assert decision.decision == DecisionType.WATCH_SELL


def test_range_rejection_high_confidence_remains_watch_not_buy_sell() -> None:
    """RANGE_REJECTION must never emit BUY/SELL."""
    base_time = datetime(2026, 4, 24, 9, 15, tzinfo=timezone(timedelta(hours=5, minutes=30)))
    decision = DecisionEngine().evaluate(
        regime_result=_make_regime(base_time, regime="RANGE", direction="NEUTRAL"),
        setup_result=_make_setup(
            base_time,
            setup_type=SetupType.RANGE_REJECTION,
            setup_direction="BULLISH",
            confidence=74,
            confidence_band="HIGH",
        ),
    )
    assert decision.decision == DecisionType.WATCH_BUY


def test_bullish_breakout_confirmed_against_bearish_regime_is_blocked() -> None:
    """Bullish breakout confirmed in bearish regime should not confirm."""
    base_time = datetime(2026, 4, 24, 9, 15, tzinfo=timezone(timedelta(hours=5, minutes=30)))
    decision = DecisionEngine().evaluate(
        regime_result=_make_regime(base_time, regime="TREND_CONFIRMED", direction="BEARISH"),
        setup_result=_make_setup(
            base_time,
            setup_type=SetupType.BREAKOUT_CONFIRMED,
            setup_direction="BULLISH",
            confidence=80,
            confidence_band="HIGH",
        ),
    )
    assert decision.decision == DecisionType.NO_TRADE


def test_bullish_liquidity_sweep_against_bearish_regime_confidence_75_confirms_buy() -> None:
    """Reversal confirm allowed with stronger confidence."""
    base_time = datetime(2026, 4, 24, 9, 15, tzinfo=timezone(timedelta(hours=5, minutes=30)))
    decision = DecisionEngine().evaluate(
        regime_result=_make_regime(base_time, regime="TREND_CONFIRMED", direction="BEARISH"),
        setup_result=_make_setup(
            base_time,
            setup_type=SetupType.LIQUIDITY_SWEEP,
            setup_direction="BULLISH",
            confidence=75,
            confidence_band="HIGH",
        ),
    )
    assert decision.decision == DecisionType.BUY


def test_bullish_liquidity_sweep_against_bearish_regime_confidence_70_74_stays_watch() -> None:
    """Reversal setup below stronger threshold should remain WATCH."""
    base_time = datetime(2026, 4, 24, 9, 15, tzinfo=timezone(timedelta(hours=5, minutes=30)))
    decision = DecisionEngine().evaluate(
        regime_result=_make_regime(base_time, regime="TREND_CONFIRMED", direction="BEARISH"),
        setup_result=_make_setup(
            base_time,
            setup_type=SetupType.LIQUIDITY_SWEEP,
            setup_direction="BULLISH",
            confidence=72,
            confidence_band="HIGH",
        ),
    )
    assert decision.decision == DecisionType.WATCH_BUY


def test_buy_sell_not_emitted_for_non_confirm_setups() -> None:
    """Non-confirm setup types must not emit BUY/SELL."""
    base_time = datetime(2026, 4, 24, 9, 15, tzinfo=timezone(timedelta(hours=5, minutes=30)))
    engine = DecisionEngine()
    scenarios = [
        (_make_regime(base_time, regime="TREND_CONFIRMED", direction="BULLISH"), _make_setup(base_time, setup_type=SetupType.BREAKOUT_ATTEMPT, setup_direction="BULLISH", confidence=60)),
        (_make_regime(base_time, regime="TREND_CONFIRMED", direction="BEARISH"), _make_setup(base_time, setup_type=SetupType.PULLBACK, setup_direction="BEARISH", confidence=62)),
        (_make_regime(base_time, regime="OPENING_NOISE", direction="NEUTRAL"), _make_setup(base_time, setup_type=SetupType.RANGE_REJECTION, setup_direction="BULLISH", confidence=70)),
    ]
    for regime_result, setup_result in scenarios:
        decision = engine.evaluate(regime_result=regime_result, setup_result=setup_result)
        assert decision.decision not in {DecisionType.BUY, DecisionType.SELL}


def test_buy_followed_immediately_by_sell_is_blocked() -> None:
    """Immediate opposite confirmed action should be blocked by stability layer."""
    base_time = datetime(2026, 4, 24, 9, 15, tzinfo=timezone(timedelta(hours=5, minutes=30)))
    engine = DecisionEngine()
    buy_decision = engine.evaluate(
        regime_result=_make_regime(base_time, regime="TREND_CONFIRMED", direction="BULLISH"),
        setup_result=_make_setup(
            base_time,
            setup_type=SetupType.BREAKOUT_CONFIRMED,
            setup_direction="BULLISH",
            confidence=82,
            confidence_band="HIGH",
        ),
    )
    assert buy_decision.decision == DecisionType.BUY
    blocked_sell = engine.evaluate(
        regime_result=_make_regime(base_time + timedelta(minutes=1), regime="TREND_CONFIRMED", direction="BEARISH"),
        setup_result=_make_setup(
            base_time + timedelta(minutes=1),
            setup_type=SetupType.BREAKOUT_CONFIRMED,
            setup_direction="BEARISH",
            confidence=84,
            confidence_band="HIGH",
        ),
    )
    assert blocked_sell.decision in {DecisionType.WATCH_SELL, DecisionType.NO_TRADE}
    assert blocked_sell.decision != DecisionType.SELL
    assert blocked_sell.diagnostics["opposite_flip_blocked"] is True


def test_sell_followed_immediately_by_buy_is_blocked() -> None:
    """Immediate SELL->BUY reversal should be blocked."""
    base_time = datetime(2026, 4, 24, 9, 15, tzinfo=timezone(timedelta(hours=5, minutes=30)))
    engine = DecisionEngine()
    sell_decision = engine.evaluate(
        regime_result=_make_regime(base_time, regime="TREND_CONFIRMED", direction="BEARISH"),
        setup_result=_make_setup(
            base_time,
            setup_type=SetupType.BREAKOUT_CONFIRMED,
            setup_direction="BEARISH",
            confidence=82,
            confidence_band="HIGH",
        ),
    )
    assert sell_decision.decision == DecisionType.SELL
    blocked_buy = engine.evaluate(
        regime_result=_make_regime(base_time + timedelta(minutes=1), regime="TREND_CONFIRMED", direction="BULLISH"),
        setup_result=_make_setup(
            base_time + timedelta(minutes=1),
            setup_type=SetupType.BREAKOUT_CONFIRMED,
            setup_direction="BULLISH",
            confidence=84,
            confidence_band="HIGH",
        ),
    )
    assert blocked_buy.decision in {DecisionType.WATCH_BUY, DecisionType.NO_TRADE}
    assert blocked_buy.decision != DecisionType.BUY
    assert blocked_buy.diagnostics["opposite_flip_blocked"] is True


def test_opposite_confirm_allowed_after_two_completed_candles() -> None:
    """Opposite confirmed action should be allowed after cooldown window."""
    base_time = datetime(2026, 4, 24, 9, 15, tzinfo=timezone(timedelta(hours=5, minutes=30)))
    engine = DecisionEngine()
    first_buy = engine.evaluate(
        regime_result=_make_regime(base_time, regime="TREND_CONFIRMED", direction="BULLISH"),
        setup_result=_make_setup(
            base_time,
            setup_type=SetupType.BREAKOUT_CONFIRMED,
            setup_direction="BULLISH",
            confidence=80,
            confidence_band="HIGH",
        ),
    )
    assert first_buy.decision == DecisionType.BUY
    engine.evaluate(
        regime_result=_make_regime(base_time + timedelta(minutes=1), regime="TREND_CONFIRMED", direction="BEARISH"),
        setup_result=_make_setup(
            base_time + timedelta(minutes=1),
            setup_type=SetupType.PULLBACK,
            setup_direction="BEARISH",
            confidence=65,
            confidence_band="MEDIUM",
        ),
    )
    engine.evaluate(
        regime_result=_make_regime(base_time + timedelta(minutes=2), regime="TREND_CONFIRMED", direction="BEARISH"),
        setup_result=_make_setup(
            base_time + timedelta(minutes=2),
            setup_type=SetupType.PULLBACK,
            setup_direction="BEARISH",
            confidence=66,
            confidence_band="MEDIUM",
        ),
    )
    allowed_sell = engine.evaluate(
        regime_result=_make_regime(base_time + timedelta(minutes=3), regime="TREND_CONFIRMED", direction="BEARISH"),
        setup_result=_make_setup(
            base_time + timedelta(minutes=3),
            setup_type=SetupType.BREAKOUT_CONFIRMED,
            setup_direction="BEARISH",
            confidence=83,
            confidence_band="HIGH",
        ),
    )
    assert allowed_sell.decision == DecisionType.SELL


def test_watch_opposite_direction_allowed_during_cooldown() -> None:
    """Opposite WATCH should still be allowed while opposite SELL/BUY is blocked."""
    base_time = datetime(2026, 4, 24, 9, 15, tzinfo=timezone(timedelta(hours=5, minutes=30)))
    engine = DecisionEngine()
    engine.evaluate(
        regime_result=_make_regime(base_time, regime="TREND_CONFIRMED", direction="BULLISH"),
        setup_result=_make_setup(
            base_time,
            setup_type=SetupType.BREAKOUT_CONFIRMED,
            setup_direction="BULLISH",
            confidence=82,
            confidence_band="HIGH",
        ),
    )
    watch_sell = engine.evaluate(
        regime_result=_make_regime(base_time + timedelta(minutes=1), regime="TREND_CONFIRMED", direction="BEARISH"),
        setup_result=_make_setup(
            base_time + timedelta(minutes=1),
            setup_type=SetupType.BREAKOUT_ATTEMPT,
            setup_direction="BEARISH",
            confidence=60,
            confidence_band="MEDIUM",
        ),
    )
    assert watch_sell.decision == DecisionType.WATCH_SELL


def test_repeated_same_buy_within_two_candles_is_downgraded() -> None:
    """Repeated same-side BUY should be downgraded to WATCH_BUY within cooldown."""
    base_time = datetime(2026, 4, 24, 9, 15, tzinfo=timezone(timedelta(hours=5, minutes=30)))
    engine = DecisionEngine()
    first_buy = engine.evaluate(
        regime_result=_make_regime(base_time, regime="TREND_CONFIRMED", direction="BULLISH"),
        setup_result=_make_setup(
            base_time,
            setup_type=SetupType.BREAKOUT_CONFIRMED,
            setup_direction="BULLISH",
            confidence=82,
            confidence_band="HIGH",
        ),
    )
    assert first_buy.decision == DecisionType.BUY
    repeated = engine.evaluate(
        regime_result=_make_regime(base_time + timedelta(minutes=1), regime="TREND_CONFIRMED", direction="BULLISH"),
        setup_result=_make_setup(
            base_time + timedelta(minutes=1),
            setup_type=SetupType.BREAKOUT_CONFIRMED,
            setup_direction="BULLISH",
            confidence=83,
            confidence_band="HIGH",
        ),
    )
    assert repeated.decision == DecisionType.WATCH_BUY
    assert repeated.diagnostics["duplicate_action_downgraded"] is True


def test_repeated_same_sell_within_two_candles_is_downgraded() -> None:
    """Repeated same-side SELL should be downgraded to WATCH_SELL within cooldown."""
    base_time = datetime(2026, 4, 24, 9, 15, tzinfo=timezone(timedelta(hours=5, minutes=30)))
    engine = DecisionEngine()
    first_sell = engine.evaluate(
        regime_result=_make_regime(base_time, regime="TREND_CONFIRMED", direction="BEARISH"),
        setup_result=_make_setup(
            base_time,
            setup_type=SetupType.BREAKOUT_CONFIRMED,
            setup_direction="BEARISH",
            confidence=82,
            confidence_band="HIGH",
        ),
    )
    assert first_sell.decision == DecisionType.SELL
    repeated = engine.evaluate(
        regime_result=_make_regime(base_time + timedelta(minutes=1), regime="TREND_CONFIRMED", direction="BEARISH"),
        setup_result=_make_setup(
            base_time + timedelta(minutes=1),
            setup_type=SetupType.BREAKOUT_CONFIRMED,
            setup_direction="BEARISH",
            confidence=83,
            confidence_band="HIGH",
        ),
    )
    assert repeated.decision == DecisionType.WATCH_SELL
    assert repeated.diagnostics["duplicate_action_downgraded"] is True


def test_reset_state_clears_previous_stability_memory() -> None:
    """reset_state should clear anti-flip memory and allow fresh confirm."""
    base_time = datetime(2026, 4, 24, 9, 15, tzinfo=timezone(timedelta(hours=5, minutes=30)))
    engine = DecisionEngine()
    engine.evaluate(
        regime_result=_make_regime(base_time, regime="TREND_CONFIRMED", direction="BULLISH"),
        setup_result=_make_setup(
            base_time,
            setup_type=SetupType.BREAKOUT_CONFIRMED,
            setup_direction="BULLISH",
            confidence=82,
            confidence_band="HIGH",
        ),
    )
    engine.reset_state()
    sell_after_reset = engine.evaluate(
        regime_result=_make_regime(base_time + timedelta(minutes=1), regime="TREND_CONFIRMED", direction="BEARISH"),
        setup_result=_make_setup(
            base_time + timedelta(minutes=1),
            setup_type=SetupType.BREAKOUT_CONFIRMED,
            setup_direction="BEARISH",
            confidence=84,
            confidence_band="HIGH",
        ),
    )
    assert sell_after_reset.decision == DecisionType.SELL


def test_chop_blocks_buy_from_breakout_confirmed() -> None:
    """CHOP should block trend-following BUY confirms."""
    base_time = datetime(2026, 4, 24, 9, 15, tzinfo=timezone(timedelta(hours=5, minutes=30)))
    decision = DecisionEngine().evaluate(
        regime_result=_make_regime(base_time, regime="CHOP", direction="BULLISH"),
        setup_result=_make_setup(
            base_time,
            setup_type=SetupType.BREAKOUT_CONFIRMED,
            setup_direction="BULLISH",
            confidence=82,
            confidence_band="HIGH",
        ),
    )
    assert decision.decision == DecisionType.NO_TRADE
    assert decision.diagnostics["block_rule_id"] == "CHOP_TREND_BLOCK"


def test_chop_allows_watch_for_reversal_context_setups() -> None:
    """CHOP should still allow WATCH for reversal/mean-reversion contexts."""
    base_time = datetime(2026, 4, 24, 9, 15, tzinfo=timezone(timedelta(hours=5, minutes=30)))
    engine = DecisionEngine()
    for setup_type in {SetupType.RANGE_REJECTION, SetupType.LIQUIDITY_SWEEP, SetupType.FAILED_BREAKOUT}:
        decision = engine.evaluate(
            regime_result=_make_regime(base_time, regime="CHOP", direction="BEARISH"),
            setup_result=_make_setup(
                base_time,
                setup_type=setup_type,
                setup_direction="BULLISH",
                confidence=70,
                confidence_band="HIGH",
            ),
        )
        assert decision.decision == DecisionType.WATCH_BUY


def test_range_blocks_weak_breakout_confirmed_under_80() -> None:
    """RANGE should block weak breakout confirms below confidence 80."""
    base_time = datetime(2026, 4, 24, 9, 15, tzinfo=timezone(timedelta(hours=5, minutes=30)))
    decision = DecisionEngine().evaluate(
        regime_result=_make_regime(base_time, regime="RANGE", direction="BULLISH"),
        setup_result=_make_setup(
            base_time,
            setup_type=SetupType.BREAKOUT_CONFIRMED,
            setup_direction="BULLISH",
            confidence=79,
            confidence_band="HIGH",
        ),
    )
    assert decision.decision == DecisionType.NO_TRADE
    assert decision.diagnostics["block_rule_id"] == "RANGE_BREAKOUT_WEAK_BLOCK"


def test_range_allows_strong_breakout_confirmed_at_or_above_80() -> None:
    """RANGE allows stronger breakout confirms at confidence >=80."""
    base_time = datetime(2026, 4, 24, 9, 15, tzinfo=timezone(timedelta(hours=5, minutes=30)))
    decision = DecisionEngine().evaluate(
        regime_result=_make_regime(base_time, regime="RANGE", direction="BULLISH"),
        setup_result=_make_setup(
            base_time,
            setup_type=SetupType.BREAKOUT_CONFIRMED,
            setup_direction="BULLISH",
            confidence=80,
            confidence_band="HIGH",
        ),
    )
    assert decision.decision == DecisionType.BUY


def test_none_setup_always_forces_no_trade() -> None:
    """NONE setup must always hard-block to NO_TRADE."""
    base_time = datetime(2026, 4, 24, 9, 15, tzinfo=timezone(timedelta(hours=5, minutes=30)))
    decision = DecisionEngine().evaluate(
        regime_result=_make_regime(base_time, regime="TREND_CONFIRMED", direction="BULLISH"),
        setup_result=_make_setup(
            base_time,
            setup_type=SetupType.NONE,
            setup_direction="NEUTRAL",
            confidence=90,
            confidence_band="HIGH",
        ),
    )
    assert decision.decision == DecisionType.NO_TRADE
    assert decision.diagnostics["block_rule_id"] == "NONE_SETUP_BLOCK"


def test_reversal_setup_bypasses_contradictory_trend_block() -> None:
    """Reversal setups should bypass contradictory trend block."""
    base_time = datetime(2026, 4, 24, 9, 15, tzinfo=timezone(timedelta(hours=5, minutes=30)))
    decision = DecisionEngine().evaluate(
        regime_result=_make_regime(base_time, regime="TREND_CONFIRMED", direction="BEARISH"),
        setup_result=_make_setup(
            base_time,
            setup_type=SetupType.LIQUIDITY_SWEEP,
            setup_direction="BULLISH",
            confidence=70,
            confidence_band="HIGH",
        ),
    )
    assert decision.decision == DecisionType.WATCH_BUY
    assert decision.diagnostics["reversal_context_allowed"] is True
    assert decision.diagnostics["block_rule_id"] == ""


def test_block_diagnostics_include_rule_and_reason() -> None:
    """Blocked decisions should include explicit conflict diagnostics."""
    base_time = datetime(2026, 4, 24, 9, 15, tzinfo=timezone(timedelta(hours=5, minutes=30)))
    decision = DecisionEngine().evaluate(
        regime_result=_make_regime(base_time, regime="TREND_CONFIRMED", direction="BULLISH"),
        setup_result=_make_setup(
            base_time,
            setup_type=SetupType.BREAKOUT_ATTEMPT,
            setup_direction="BULLISH",
            confidence=45,
            confidence_band="LOW",
        ),
    )
    assert decision.decision == DecisionType.NO_TRADE
    assert decision.diagnostics["decision_blocked"] is True
    assert decision.diagnostics["block_rule_id"] == "LOW_CONFIDENCE_BLOCK"
    assert isinstance(decision.diagnostics["block_reason"], str)


def test_snapshot_includes_decision_block_structure() -> None:
    """Replay snapshot should include valid decision scaffold block."""
    csv_path = TEST_TMP_DIR / "decision_scaffold_sample.csv"
    csv_path.parent.mkdir(parents=True, exist_ok=True)
    csv_path.write_text(
        "\n".join(
            [
                "timestamp,instrument,open,high,low,close,volume",
                "2026-04-24T09:15:00+05:30,NIFTY,100.0,101.0,99.8,100.5,100",
                "2026-04-24T09:16:00+05:30,NIFTY,100.5,101.4,100.4,101.2,120",
            ]
        )
        + "\n",
        encoding="utf-8",
    )
    replay_path = TEST_TMP_DIR / "decision_scaffold_replay.json"
    snapshot_path = TEST_TMP_DIR / "decision_scaffold_snapshot.json"

    rows = PulseXReplayService().run(
        csv_path=csv_path,
        output_path=replay_path,
        snapshot_output_path=snapshot_path,
    )

    assert len(rows) == 2
    snapshot = json.loads(snapshot_path.read_text(encoding="utf-8"))
    assert "decision" in snapshot
    assert snapshot["decision"]["decision"] in {"NO_TRADE", "WATCH_BUY", "WATCH_SELL", "BUY", "SELL"}
    assert snapshot["decision"]["direction"] in {"NEUTRAL", "BULLISH", "BEARISH"}
    assert 0 <= snapshot["decision"]["confidence"] <= 90
    assert snapshot["decision"]["diagnostics"]["decision_reason_stage"] in {"watch_logic", "confirm_logic"}


def test_replay_pipeline_no_exceptions_with_decision_scaffold() -> None:
    """Replay pipeline should run and persist scaffold decision fields."""
    csv_path = TEST_TMP_DIR / "decision_pipeline_sample.csv"
    csv_path.parent.mkdir(parents=True, exist_ok=True)
    csv_path.write_text(
        "\n".join(
            [
                "timestamp,instrument,open,high,low,close,volume",
                "2026-04-24T09:15:00+05:30,NIFTY,100.0,100.8,99.8,100.2,90",
                "2026-04-24T09:16:00+05:30,NIFTY,100.2,100.9,100.1,100.7,95",
                "2026-04-24T09:17:00+05:30,NIFTY,100.7,101.1,100.6,100.9,98",
            ]
        )
        + "\n",
        encoding="utf-8",
    )
    replay_path = TEST_TMP_DIR / "decision_pipeline_replay.json"
    snapshot_path = TEST_TMP_DIR / "decision_pipeline_snapshot.json"

    rows = PulseXReplayService().run(
        csv_path=csv_path,
        output_path=replay_path,
        snapshot_output_path=snapshot_path,
    )
    assert len(rows) == 3
    snapshot = json.loads(snapshot_path.read_text(encoding="utf-8"))
    assert isinstance(snapshot["decision"], dict)
    required = {"timestamp", "instrument", "decision", "direction", "confidence", "reason", "diagnostics"}
    assert required.issubset(set(snapshot["decision"].keys()))
