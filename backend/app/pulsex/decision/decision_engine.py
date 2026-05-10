"""Decision engine with confirm/watch and stability layer for Phase 3."""

from __future__ import annotations

from backend.app.pulsex.decision.decision_diagnostics import build_decision_diagnostics
from backend.app.pulsex.decision.decision_model import DecisionResult
from backend.app.pulsex.decision.decision_types import DecisionType
from backend.app.pulsex.regime.regime_model import RegimeResult
from backend.app.pulsex.setup.setup_model import SetupResult
from backend.app.pulsex.setup.setup_types import SetupType

WATCH_THRESHOLD = 50
CONFIRM_THRESHOLD = 70
REVERSAL_CONFIRM_THRESHOLD = 75
STABILITY_COOLDOWN_CANDLES = 2
LOW_CONFIDENCE_BLOCK_THRESHOLD = 50

WATCH_ALLOWED_SETUPS: set[SetupType] = {
    SetupType.BREAKOUT_ATTEMPT,
    SetupType.PULLBACK,
    SetupType.RANGE_REJECTION,
    SetupType.LIQUIDITY_SWEEP,
    SetupType.FAILED_BREAKOUT,
}
CONFIRM_ALLOWED_SETUPS: set[SetupType] = {
    SetupType.BREAKOUT_CONFIRMED,
    SetupType.LIQUIDITY_SWEEP,
    SetupType.FAILED_BREAKOUT,
}
REVERSAL_ALLOWED_SETUPS: set[SetupType] = {
    SetupType.FAILED_BREAKOUT,
    SetupType.LIQUIDITY_SWEEP,
    SetupType.RANGE_REJECTION,
}


class DecisionEngine:
    """Decision engine with confirmation, watch, and anti-flip safeguards."""

    def __init__(self) -> None:
        self.reset_state()

    def reset_state(self) -> None:
        """Reset in-memory state for deterministic tests."""
        self._last_decision: DecisionType | None = None
        self._last_direction: str = "NEUTRAL"
        self._last_decision_timestamp: str | None = None
        self._candles_since_last_action: int = 0
        self._last_action_decision: DecisionType | None = None

    def evaluate(self, regime_result: RegimeResult, setup_result: SetupResult) -> DecisionResult:
        """Return BUY/SELL confirmation first, then WATCH, otherwise NO_TRADE."""
        setup_band = str(setup_result.diagnostics.get("confidence_band", self._band_from_confidence(setup_result.confidence)))
        regime_aligned = setup_result.setup_direction == regime_result.direction
        regime_alignment_required = setup_result.setup_type == SetupType.BREAKOUT_CONFIRMED
        reversal_confirm_allowed_type = setup_result.setup_type in {SetupType.LIQUIDITY_SWEEP, SetupType.FAILED_BREAKOUT}
        contradiction_blocked, contradiction_reason, allowed_reversal = self._contradiction_status(
            regime_direction=regime_result.direction,
            setup_direction=setup_result.setup_direction,
            setup_type=setup_result.setup_type,
        )

        if regime_result.regime == "OPENING_NOISE":
            decision = self._no_trade(
                regime_result=regime_result,
                setup_result=setup_result,
                setup_band=setup_band,
                contradiction_blocked=False,
                contradiction_reason="opening_noise_block",
                allowed_reversal_context=allowed_reversal,
                decision_reason_stage="confirm_logic",
                confirmation_blocked_reason="opening_noise_block",
                regime_alignment_required=regime_alignment_required,
                regime_aligned=regime_aligned,
                reversal_confirm_allowed=False,
            )
            return self._finalize_decision(decision=decision, regime_result=regime_result, setup_result=setup_result)

        confirm_decision = self._evaluate_confirm(
            regime_result=regime_result,
            setup_result=setup_result,
            setup_band=setup_band,
            regime_aligned=regime_aligned,
            regime_alignment_required=regime_alignment_required,
            reversal_confirm_allowed_type=reversal_confirm_allowed_type,
        )
        if confirm_decision is not None:
            return self._finalize_decision(decision=confirm_decision, regime_result=regime_result, setup_result=setup_result)

        if setup_result.setup_type not in WATCH_ALLOWED_SETUPS:
            decision = self._no_trade(
                regime_result=regime_result,
                setup_result=setup_result,
                setup_band=setup_band,
                contradiction_blocked=False,
                contradiction_reason="setup_type_not_watchable",
                allowed_reversal_context=allowed_reversal,
                decision_reason_stage="watch_logic",
                confirmation_blocked_reason="setup_type_not_confirmable",
                regime_alignment_required=regime_alignment_required,
                regime_aligned=regime_aligned,
                reversal_confirm_allowed=False,
            )
            return self._finalize_decision(decision=decision, regime_result=regime_result, setup_result=setup_result)

        if setup_result.confidence < WATCH_THRESHOLD:
            decision = self._no_trade(
                regime_result=regime_result,
                setup_result=setup_result,
                setup_band=setup_band,
                contradiction_blocked=False,
                contradiction_reason="confidence_below_watch_threshold",
                allowed_reversal_context=allowed_reversal,
                decision_reason_stage="watch_logic",
                confirmation_blocked_reason="confidence_below_confirm_threshold",
                regime_alignment_required=regime_alignment_required,
                regime_aligned=regime_aligned,
                reversal_confirm_allowed=False,
            )
            return self._finalize_decision(decision=decision, regime_result=regime_result, setup_result=setup_result)

        if contradiction_blocked:
            decision = self._no_trade(
                regime_result=regime_result,
                setup_result=setup_result,
                setup_band=setup_band,
                contradiction_blocked=True,
                contradiction_reason=contradiction_reason,
                allowed_reversal_context=allowed_reversal,
                decision_reason_stage="watch_logic",
                confirmation_blocked_reason="contradiction_blocked",
                regime_alignment_required=regime_alignment_required,
                regime_aligned=regime_aligned,
                reversal_confirm_allowed=False,
            )
            return self._finalize_decision(decision=decision, regime_result=regime_result, setup_result=setup_result)

        if setup_result.setup_direction == "BULLISH":
            decision_type = DecisionType.WATCH_BUY
            direction = "BULLISH"
            reason = f"Watching bullish setup: {setup_result.setup_type.value.lower()} with sufficient confidence"
        elif setup_result.setup_direction == "BEARISH":
            decision_type = DecisionType.WATCH_SELL
            direction = "BEARISH"
            reason = f"Watching bearish setup: {setup_result.setup_type.value.lower()} with sufficient confidence"
        else:
            decision = self._no_trade(
                regime_result=regime_result,
                setup_result=setup_result,
                setup_band=setup_band,
                contradiction_blocked=False,
                contradiction_reason="neutral_setup_direction",
                allowed_reversal_context=allowed_reversal,
                decision_reason_stage="watch_logic",
                confirmation_blocked_reason="neutral_setup_direction",
                regime_alignment_required=regime_alignment_required,
                regime_aligned=regime_aligned,
                reversal_confirm_allowed=False,
            )
            return self._finalize_decision(decision=decision, regime_result=regime_result, setup_result=setup_result)

        watch_decision = DecisionResult(
            timestamp=regime_result.timestamp,
            instrument=regime_result.instrument,
            decision=decision_type,
            direction=direction,
            confidence=min(80, setup_result.confidence),
            reason=reason,
            diagnostics=build_decision_diagnostics(
                setup_type=setup_result.setup_type.value,
                setup_direction=setup_result.setup_direction,
                regime=regime_result.regime,
                regime_direction=regime_result.direction,
                decision_reason_stage="watch_logic",
                watch_logic_enabled=True,
                setup_confidence=setup_result.confidence,
                setup_confidence_band=setup_band,
                watch_threshold=WATCH_THRESHOLD,
                contradiction_blocked=False,
                contradiction_reason="",
                allowed_reversal_context=allowed_reversal,
                confirm_logic_enabled=True,
                confirm_threshold=CONFIRM_THRESHOLD,
                confirmation_allowed=False,
                confirmation_blocked_reason="watch_context_only",
                confirmation_setup_type=setup_result.setup_type.value,
                regime_alignment_required=regime_alignment_required,
                regime_aligned=regime_aligned,
                reversal_confirm_allowed=False,
            ),
        )
        return self._finalize_decision(decision=watch_decision, regime_result=regime_result, setup_result=setup_result)

    def _finalize_decision(
        self,
        *,
        decision: DecisionResult,
        regime_result: RegimeResult,
        setup_result: SetupResult,
    ) -> DecisionResult:
        filtered = self._apply_conflict_filter(decision=decision, regime_result=regime_result, setup_result=setup_result)
        return self._apply_stability_layer(decision=filtered, regime_result=regime_result, setup_result=setup_result)

    def _evaluate_confirm(
        self,
        *,
        regime_result: RegimeResult,
        setup_result: SetupResult,
        setup_band: str,
        regime_aligned: bool,
        regime_alignment_required: bool,
        reversal_confirm_allowed_type: bool,
    ) -> DecisionResult | None:
        if setup_result.setup_type not in CONFIRM_ALLOWED_SETUPS:
            return None
        if setup_result.setup_direction not in {"BULLISH", "BEARISH"}:
            return None
        if setup_result.confidence < CONFIRM_THRESHOLD or setup_band != "HIGH":
            return None

        against_regime = setup_result.setup_direction != regime_result.direction
        if regime_alignment_required and not regime_aligned:
            return None

        reversal_allowed = False
        if reversal_confirm_allowed_type and against_regime:
            reversal_allowed = setup_result.confidence >= REVERSAL_CONFIRM_THRESHOLD
            if not reversal_allowed:
                return None

        if setup_result.setup_direction == "BULLISH":
            decision = DecisionType.BUY
            direction = "BULLISH"
            if setup_result.setup_type == SetupType.BREAKOUT_CONFIRMED:
                reason = "BUY confirmed from bullish breakout confirmation"
            elif setup_result.setup_type == SetupType.LIQUIDITY_SWEEP:
                reason = "BUY confirmed from bullish liquidity sweep reversal"
            else:
                reason = "BUY confirmed from bullish failed breakout reversal"
        else:
            decision = DecisionType.SELL
            direction = "BEARISH"
            if setup_result.setup_type == SetupType.BREAKOUT_CONFIRMED:
                reason = "SELL confirmed from bearish breakout confirmation"
            elif setup_result.setup_type == SetupType.LIQUIDITY_SWEEP:
                reason = "SELL confirmed from bearish liquidity sweep reversal"
            else:
                reason = "SELL confirmed from bearish failed breakout reversal"

        return DecisionResult(
            timestamp=regime_result.timestamp,
            instrument=regime_result.instrument,
            decision=decision,
            direction=direction,
            confidence=min(90, setup_result.confidence),
            reason=reason,
            diagnostics=build_decision_diagnostics(
                setup_type=setup_result.setup_type.value,
                setup_direction=setup_result.setup_direction,
                regime=regime_result.regime,
                regime_direction=regime_result.direction,
                decision_reason_stage="confirm_logic",
                watch_logic_enabled=True,
                setup_confidence=setup_result.confidence,
                setup_confidence_band=setup_band,
                watch_threshold=WATCH_THRESHOLD,
                contradiction_blocked=False,
                contradiction_reason="",
                allowed_reversal_context=setup_result.setup_type in REVERSAL_ALLOWED_SETUPS,
                confirm_logic_enabled=True,
                confirm_threshold=CONFIRM_THRESHOLD,
                confirmation_allowed=True,
                confirmation_blocked_reason="",
                confirmation_setup_type=setup_result.setup_type.value,
                regime_alignment_required=regime_alignment_required,
                regime_aligned=regime_aligned,
                reversal_confirm_allowed=reversal_allowed,
            ),
        )

    def _no_trade(
        self,
        *,
        regime_result: RegimeResult,
        setup_result: SetupResult,
        setup_band: str,
        contradiction_blocked: bool,
        contradiction_reason: str,
        allowed_reversal_context: bool,
        decision_reason_stage: str,
        confirmation_blocked_reason: str,
        regime_alignment_required: bool,
        regime_aligned: bool,
        reversal_confirm_allowed: bool,
    ) -> DecisionResult:
        return DecisionResult(
            timestamp=regime_result.timestamp,
            instrument=regime_result.instrument,
            decision=DecisionType.NO_TRADE,
            direction="NEUTRAL",
            confidence=0,
            reason="No actionable watch context",
            diagnostics=build_decision_diagnostics(
                setup_type=setup_result.setup_type.value,
                setup_direction=setup_result.setup_direction,
                regime=regime_result.regime,
                regime_direction=regime_result.direction,
                decision_reason_stage=decision_reason_stage,
                watch_logic_enabled=True,
                setup_confidence=setup_result.confidence,
                setup_confidence_band=setup_band,
                watch_threshold=WATCH_THRESHOLD,
                contradiction_blocked=contradiction_blocked,
                contradiction_reason=contradiction_reason,
                allowed_reversal_context=allowed_reversal_context,
                confirm_logic_enabled=True,
                confirm_threshold=CONFIRM_THRESHOLD,
                confirmation_allowed=False,
                confirmation_blocked_reason=confirmation_blocked_reason,
                confirmation_setup_type=setup_result.setup_type.value,
                regime_alignment_required=regime_alignment_required,
                regime_aligned=regime_aligned,
                reversal_confirm_allowed=reversal_confirm_allowed,
            ),
        )

    def _apply_stability_layer(
        self,
        *,
        decision: DecisionResult,
        regime_result: RegimeResult,
        setup_result: SetupResult,
    ) -> DecisionResult:
        previous_decision = self._last_decision.value if self._last_decision is not None else "NONE"
        previous_direction = self._last_direction
        candles_since_last_action = self._candles_since_last_action
        opposite_flip_blocked = False
        duplicate_action_downgraded = False
        stability_reason = "stability_ok"
        adjusted = decision

        if decision.decision in {DecisionType.BUY, DecisionType.SELL} and self._last_action_decision is not None:
            is_opposite = (
                (self._last_action_decision == DecisionType.BUY and decision.decision == DecisionType.SELL)
                or (self._last_action_decision == DecisionType.SELL and decision.decision == DecisionType.BUY)
            )
            is_duplicate = self._last_action_decision == decision.decision
            in_cooldown = self._candles_since_last_action < STABILITY_COOLDOWN_CANDLES

            if is_opposite and in_cooldown:
                opposite_flip_blocked = True
                stability_reason = "opposite_flip_blocked_within_cooldown"
                adjusted = self._downgrade_confirm_to_watch(
                    regime_result=regime_result,
                    setup_result=setup_result,
                    reason=f"Watching {setup_result.setup_direction.lower()} setup during opposite-action cooldown",
                )
            elif is_duplicate and in_cooldown:
                duplicate_action_downgraded = True
                stability_reason = "duplicate_action_downgraded_within_cooldown"
                adjusted = self._downgrade_confirm_to_watch(
                    regime_result=regime_result,
                    setup_result=setup_result,
                    reason=f"Watching {setup_result.setup_direction.lower()} setup to avoid duplicate action spam",
                )

        diagnostics = {
            **adjusted.diagnostics,
            "stability_layer_enabled": True,
            "previous_decision": previous_decision,
            "previous_direction": previous_direction,
            "candles_since_last_action": candles_since_last_action,
            "opposite_flip_blocked": opposite_flip_blocked,
            "duplicate_action_downgraded": duplicate_action_downgraded,
            "stability_reason": stability_reason,
        }
        final = DecisionResult(
            timestamp=adjusted.timestamp,
            instrument=adjusted.instrument,
            decision=adjusted.decision,
            direction=adjusted.direction,
            confidence=adjusted.confidence,
            reason=adjusted.reason,
            diagnostics=diagnostics,
        )
        self._update_state(final)
        return final

    def _apply_conflict_filter(
        self,
        *,
        decision: DecisionResult,
        regime_result: RegimeResult,
        setup_result: SetupResult,
    ) -> DecisionResult:
        reversal_context_allowed = setup_result.setup_type in REVERSAL_ALLOWED_SETUPS
        block_rule_id = ""
        block_reason = ""
        decision_blocked = False

        if setup_result.setup_type == SetupType.NONE:
            decision_blocked = True
            block_rule_id = "NONE_SETUP_BLOCK"
            block_reason = "setup type NONE cannot emit actionable decisions"
        elif setup_result.confidence < LOW_CONFIDENCE_BLOCK_THRESHOLD:
            decision_blocked = True
            block_rule_id = "LOW_CONFIDENCE_BLOCK"
            block_reason = "setup confidence below hard decision threshold"
        elif regime_result.regime == "OPENING_NOISE":
            decision_blocked = True
            block_rule_id = "OPENING_NOISE_BLOCK"
            block_reason = "opening noise blocks watch and confirm decisions"
        elif (
            regime_result.regime == "CHOP"
            and decision.decision in {DecisionType.BUY, DecisionType.SELL}
            and setup_result.setup_type in {SetupType.BREAKOUT_CONFIRMED, SetupType.PULLBACK}
        ):
            decision_blocked = True
            block_rule_id = "CHOP_TREND_BLOCK"
            block_reason = "chop regime blocks trend-following confirm decisions"
        elif (
            regime_result.regime == "RANGE"
            and decision.decision in {DecisionType.BUY, DecisionType.SELL}
            and setup_result.setup_type == SetupType.BREAKOUT_CONFIRMED
            and setup_result.confidence < 80
        ):
            decision_blocked = True
            block_rule_id = "RANGE_BREAKOUT_WEAK_BLOCK"
            block_reason = "range breakout confirmation requires confidence >= 80"
        elif (
            not reversal_context_allowed
            and setup_result.setup_type in {SetupType.BREAKOUT_CONFIRMED, SetupType.BREAKOUT_ATTEMPT, SetupType.PULLBACK}
            and (
                (
                    setup_result.setup_direction == "BULLISH" and regime_result.direction == "BEARISH"
                )
                or (
                    setup_result.setup_direction == "BEARISH" and regime_result.direction == "BULLISH"
                )
            )
        ):
            decision_blocked = True
            block_rule_id = "CONTRADICTORY_TREND_BLOCK"
            block_reason = "trend-following setup contradicts regime direction"

        diagnostics = {
            **decision.diagnostics,
            "conflict_filter_enabled": True,
            "decision_blocked": decision_blocked,
            "block_reason": block_reason,
            "block_rule_id": block_rule_id,
            "blocked_original_decision": decision.decision.value if decision_blocked else "",
            "reversal_context_allowed": reversal_context_allowed,
        }
        if not decision_blocked:
            return DecisionResult(
                timestamp=decision.timestamp,
                instrument=decision.instrument,
                decision=decision.decision,
                direction=decision.direction,
                confidence=decision.confidence,
                reason=decision.reason,
                diagnostics=diagnostics,
            )
        return DecisionResult(
            timestamp=decision.timestamp,
            instrument=decision.instrument,
            decision=DecisionType.NO_TRADE,
            direction="NEUTRAL",
            confidence=0,
            reason="No actionable watch context",
            diagnostics=diagnostics,
        )

    def _downgrade_confirm_to_watch(
        self,
        *,
        regime_result: RegimeResult,
        setup_result: SetupResult,
        reason: str,
    ) -> DecisionResult:
        if setup_result.setup_direction == "BULLISH":
            decision = DecisionType.WATCH_BUY
            direction = "BULLISH"
        elif setup_result.setup_direction == "BEARISH":
            decision = DecisionType.WATCH_SELL
            direction = "BEARISH"
        else:
            decision = DecisionType.NO_TRADE
            direction = "NEUTRAL"
            reason = "No actionable watch context"

        return DecisionResult(
            timestamp=regime_result.timestamp,
            instrument=regime_result.instrument,
            decision=decision,
            direction=direction,
            confidence=min(80, setup_result.confidence),
            reason=reason,
            diagnostics=build_decision_diagnostics(
                setup_type=setup_result.setup_type.value,
                setup_direction=setup_result.setup_direction,
                regime=regime_result.regime,
                regime_direction=regime_result.direction,
                decision_reason_stage="confirm_logic",
                watch_logic_enabled=True,
                setup_confidence=setup_result.confidence,
                setup_confidence_band=str(
                    setup_result.diagnostics.get("confidence_band", self._band_from_confidence(setup_result.confidence))
                ),
                watch_threshold=WATCH_THRESHOLD,
                contradiction_blocked=False,
                contradiction_reason="",
                allowed_reversal_context=setup_result.setup_type in REVERSAL_ALLOWED_SETUPS,
                confirm_logic_enabled=True,
                confirm_threshold=CONFIRM_THRESHOLD,
                confirmation_allowed=False,
                confirmation_blocked_reason="stability_layer_downgrade",
                confirmation_setup_type=setup_result.setup_type.value,
                regime_alignment_required=setup_result.setup_type == SetupType.BREAKOUT_CONFIRMED,
                regime_aligned=setup_result.setup_direction == regime_result.direction,
                reversal_confirm_allowed=False,
            ),
        )

    def _update_state(self, decision: DecisionResult) -> None:
        if decision.decision in {DecisionType.BUY, DecisionType.SELL}:
            self._last_action_decision = decision.decision
            self._candles_since_last_action = 0
        elif self._last_action_decision is not None:
            self._candles_since_last_action += 1
        self._last_decision = decision.decision
        self._last_direction = decision.direction
        self._last_decision_timestamp = decision.timestamp.isoformat()

    def _contradiction_status(
        self,
        *,
        regime_direction: str,
        setup_direction: str,
        setup_type: SetupType,
    ) -> tuple[bool, str, bool]:
        allowed_reversal = setup_type in REVERSAL_ALLOWED_SETUPS
        if allowed_reversal:
            return False, "", True
        if setup_direction == "BULLISH" and regime_direction == "BEARISH" and setup_type in {
            SetupType.BREAKOUT_ATTEMPT,
            SetupType.PULLBACK,
        }:
            return True, "bullish_watch_blocked_by_bearish_regime", False
        if setup_direction == "BEARISH" and regime_direction == "BULLISH" and setup_type in {
            SetupType.BREAKOUT_ATTEMPT,
            SetupType.PULLBACK,
        }:
            return True, "bearish_watch_blocked_by_bullish_regime", False
        return False, "", False

    def _band_from_confidence(self, confidence: int) -> str:
        if confidence <= 40:
            return "LOW"
        if confidence <= 70:
            return "MEDIUM"
        return "HIGH"
