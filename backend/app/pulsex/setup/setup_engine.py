"""Setup classification engine scaffold for Phase 2."""

from __future__ import annotations

from backend.app.pulsex.data.candle_model import Candle
from backend.app.pulsex.indicators.ema import ema
from backend.app.pulsex.indicators.structure import body_strength_percent, recent_swing_high, recent_swing_low
from backend.app.pulsex.indicators.vwap import running_session_vwap
from backend.app.pulsex.regime.regime_model import RegimeResult
from backend.app.pulsex.setup.setup_diagnostics import build_setup_diagnostics, placeholder_setup_diagnostics
from backend.app.pulsex.setup.setup_model import SetupResult
from backend.app.pulsex.setup.setup_types import SETUP_PRIORITY, SetupType

NEAR_LEVEL_THRESHOLD = 0.0015


class SetupEngine:
    """Minimal deterministic setup engine for breakout-attempt detection."""

    def evaluate(self, candles: list[Candle], regime_result: RegimeResult) -> SetupResult:
        """Evaluate setup candidates and return one winner by configured priority."""
        if not candles:
            result = self._with_conflict_diagnostics(
                SetupResult(
                    timestamp=regime_result.timestamp,
                    instrument=regime_result.instrument,
                    setup_type=SetupType.NONE,
                    setup_direction="NEUTRAL",
                    confidence=0,
                    context={},
                    reason="setup classification not implemented",
                    diagnostics=placeholder_setup_diagnostics(),
                ),
                [],
            )
            return self._with_enriched_diagnostics(
                selected=result,
                latest=None,
                regime_result=regime_result,
                swing_high=None,
                swing_low=None,
            )

        latest = candles[-1]
        vwap_series = running_session_vwap(candles)
        latest_vwap = vwap_series[-1] if vwap_series else latest.close
        swing_high = recent_swing_high(candles, lookback=10)
        swing_low = recent_swing_low(candles, lookback=10)
        previous = candles[-2] if len(candles) >= 2 else None
        close_series = [c.close for c in candles]
        ema20_series = ema(close_series, period=20) if close_series else []
        latest_ema20 = ema20_series[-1] if ema20_series else None

        candidates: list[SetupResult] = []

        maybe = self._evaluate_failed_breakout(
            latest=latest,
            previous=previous,
            swing_high=swing_high,
            swing_low=swing_low,
        )
        if maybe is not None:
            candidates.append(maybe)

        maybe = self._evaluate_liquidity_sweep(
            latest=latest,
            previous=previous,
            swing_high=swing_high,
            swing_low=swing_low,
            regime_result=regime_result,
        )
        if maybe is not None:
            candidates.append(maybe)

        maybe = self._evaluate_bullish_confirmed(
            latest=latest,
            previous=previous,
            swing_high=swing_high,
            latest_vwap=latest_vwap,
            regime_result=regime_result,
            candle_count=len(candles),
        )
        if maybe is not None:
            candidates.append(maybe)

        maybe = self._evaluate_bearish_confirmed(
            latest=latest,
            previous=previous,
            swing_low=swing_low,
            latest_vwap=latest_vwap,
            regime_result=regime_result,
            candle_count=len(candles),
        )
        if maybe is not None:
            candidates.append(maybe)

        maybe = self._evaluate_bullish_attempt(
            latest=latest,
            swing_high=swing_high,
            latest_vwap=latest_vwap,
            regime_result=regime_result,
        )
        if maybe is not None:
            candidates.append(maybe)

        maybe = self._evaluate_bearish_attempt(
            latest=latest,
            swing_low=swing_low,
            latest_vwap=latest_vwap,
            regime_result=regime_result,
        )
        if maybe is not None:
            candidates.append(maybe)

        maybe = self._evaluate_bullish_pullback(
            latest=latest,
            swing_low=swing_low,
            latest_vwap=latest_vwap,
            latest_ema20=latest_ema20,
            regime_result=regime_result,
        )
        if maybe is not None:
            candidates.append(maybe)

        maybe = self._evaluate_bearish_pullback(
            latest=latest,
            swing_high=swing_high,
            latest_vwap=latest_vwap,
            latest_ema20=latest_ema20,
            regime_result=regime_result,
        )
        if maybe is not None:
            candidates.append(maybe)

        maybe = self._evaluate_bullish_range_rejection(
            latest=latest,
            swing_low=swing_low,
            regime_result=regime_result,
        )
        if maybe is not None:
            candidates.append(maybe)

        maybe = self._evaluate_bearish_range_rejection(
            latest=latest,
            swing_high=swing_high,
            regime_result=regime_result,
        )
        if maybe is not None:
            candidates.append(maybe)

        if not candidates:
            result = self._with_conflict_diagnostics(
                SetupResult(
                    timestamp=regime_result.timestamp,
                    instrument=regime_result.instrument,
                    setup_type=SetupType.NONE,
                    setup_direction="NEUTRAL",
                    confidence=0,
                    context={},
                    reason="setup classification not implemented",
                    diagnostics=placeholder_setup_diagnostics(),
                ),
                [],
            )
            return self._with_enriched_diagnostics(
                selected=result,
                latest=latest,
                regime_result=regime_result,
                swing_high=swing_high,
                swing_low=swing_low,
            )

        winner = min(candidates, key=lambda item: SETUP_PRIORITY.index(item.setup_type))
        result = self._with_conflict_diagnostics(winner, candidates)
        return self._with_enriched_diagnostics(
            selected=result,
            latest=latest,
            regime_result=regime_result,
            swing_high=swing_high,
            swing_low=swing_low,
        )

    def _with_conflict_diagnostics(self, selected: SetupResult, candidates: list[SetupResult]) -> SetupResult:
        """Attach deterministic priority-resolution diagnostics to setup result."""
        candidate_types = [candidate.setup_type.value for candidate in candidates]
        suppressed = [setup for setup in candidate_types if setup != selected.setup_type.value]
        if suppressed:
            priority_reason = f"{selected.setup_type.value} overrides {suppressed[0]}"
        else:
            priority_reason = "single_setup_candidate" if candidates else "no_setup_candidate"
        diagnostics = {
            **selected.diagnostics,
            "candidate_setups": candidate_types,
            "selected_setup": selected.setup_type.value,
            "suppressed_setups": suppressed,
            "priority_reason": priority_reason,
        }
        return SetupResult(
            timestamp=selected.timestamp,
            instrument=selected.instrument,
            setup_type=selected.setup_type,
            setup_direction=selected.setup_direction,
            confidence=selected.confidence,
            context=selected.context,
            reason=selected.reason,
            diagnostics=diagnostics,
        )

    def _with_enriched_diagnostics(
        self,
        *,
        selected: SetupResult,
        latest: Candle | None,
        regime_result: RegimeResult,
        swing_high: float | None,
        swing_low: float | None,
    ) -> SetupResult:
        """Attach structured, human-readable diagnostics without changing detection behavior."""
        diagnostics = dict(selected.diagnostics)
        swing_level = selected.context.get("swing_level")
        swing_level_type = self._swing_level_type(swing_level, swing_high, swing_low)
        level_tested = bool(diagnostics.get("swing_level_test", False))

        distance_from_level = 0.0
        if latest is not None and swing_level is not None and latest.close != 0:
            distance_from_level = abs(latest.close - swing_level) / latest.close

        trend_alignment = self._trend_alignment(selected, regime_result)
        candle_range_percent = 0.0
        wick_strength = float(diagnostics.get("sweep_wick_strength", 0.0))
        volatility_label = "LOW"
        if latest is not None and latest.close != 0:
            candle_range_percent = (latest.high - latest.low) / latest.close
            if wick_strength == 0.0:
                candle_range = latest.high - latest.low
                if candle_range > 0:
                    lower_wick = (min(latest.open, latest.close) - latest.low) / candle_range
                    upper_wick = (latest.high - max(latest.open, latest.close)) / candle_range
                    wick_strength = max(lower_wick, upper_wick)
            if candle_range_percent > 0.005:
                volatility_label = "HIGH"
            elif candle_range_percent >= 0.002:
                volatility_label = "MEDIUM"

        diagnostics.update(
            {
                "structure_state": {"state": self._structure_state(selected.setup_type)},
                "level_context": {
                    "distance_from_swing_level": round(distance_from_level, 6),
                    "swing_level_type": swing_level_type,
                    "level_tested": level_tested,
                },
                "trend_context": {
                    "regime": regime_result.regime,
                    "regime_direction": regime_result.direction,
                    "trend_alignment": trend_alignment,
                },
                "volatility_context": {
                    "candle_range_percent": round(candle_range_percent, 6),
                    "wick_strength": round(wick_strength, 6),
                    "volatility_label": volatility_label,
                },
                "setup_summary": self._setup_summary(selected.setup_type),
            }
        )
        return SetupResult(
            timestamp=selected.timestamp,
            instrument=selected.instrument,
            setup_type=selected.setup_type,
            setup_direction=selected.setup_direction,
            confidence=selected.confidence,
            context=selected.context,
            reason=selected.reason,
            diagnostics=diagnostics,
        )

    def _structure_state(self, setup_type: SetupType) -> str:
        mapping: dict[SetupType, str] = {
            SetupType.FAILED_BREAKOUT: "BROKEN",
            SetupType.BREAKOUT_CONFIRMED: "BREAKING",
            SetupType.BREAKOUT_ATTEMPT: "TESTING",
        }
        return mapping.get(setup_type, "INTACT")

    def _swing_level_type(self, swing_level: float | None, swing_high: float | None, swing_low: float | None) -> str:
        if swing_level is None:
            return "NONE"
        if swing_high is not None and abs(swing_level - swing_high) < 1e-9:
            return "HIGH"
        if swing_low is not None and abs(swing_level - swing_low) < 1e-9:
            return "LOW"
        return "NONE"

    def _trend_alignment(self, selected: SetupResult, regime_result: RegimeResult) -> bool:
        if selected.setup_direction == "NEUTRAL":
            return regime_result.direction == "NEUTRAL"
        return selected.setup_direction == regime_result.direction

    def _setup_summary(self, setup_type: SetupType) -> str:
        summaries: dict[SetupType, str] = {
            SetupType.FAILED_BREAKOUT: "Breakout failed at swing high, price rejected back inside range",
            SetupType.LIQUIDITY_SWEEP: "Price swept below swing low and reclaimed with strong wick",
            SetupType.BREAKOUT_CONFIRMED: "Price closed above swing high with continuation strength",
            SetupType.BREAKOUT_ATTEMPT: "Price is testing a swing level for potential breakout",
            SetupType.PULLBACK: "Price pulling back toward VWAP within uptrend",
            SetupType.RANGE_REJECTION: "Price rejected from range boundary",
            SetupType.NONE: "No setup detected for current candle context",
        }
        return summaries.get(setup_type, "No setup detected for current candle context")

    def _evaluate_liquidity_sweep(
        self,
        *,
        latest: Candle,
        previous: Candle | None,
        swing_high: float | None,
        swing_low: float | None,
        regime_result: RegimeResult,
    ) -> SetupResult | None:
        """Detect wick-based liquidity sweep and reclaim in same candle."""
        _ = previous, regime_result
        candle_range = latest.high - latest.low
        if candle_range <= 0:
            return None

        lower_wick_strength = (min(latest.open, latest.close) - latest.low) / candle_range
        upper_wick_strength = (latest.high - max(latest.open, latest.close)) / candle_range

        if swing_low is not None:
            reclaimed_above = latest.close > swing_low
            swept_below = latest.low < swing_low
            if swept_below and reclaimed_above and lower_wick_strength > 0.4:
                confidence = 25 + 20 + 15 + 10
                return SetupResult(
                    timestamp=latest.timestamp,
                    instrument=latest.instrument,
                    setup_type=SetupType.LIQUIDITY_SWEEP,
                    setup_direction="BULLISH",
                    confidence=min(70, confidence),
                    context={"swing_level": swing_low},
                    reason="Bullish liquidity sweep below swing low with strong reclaim",
                    diagnostics=build_setup_diagnostics(
                        structure_break_detected=True,
                        swing_level_test=True,
                        structure_intact=True,
                        liquidity_sweep_detected=True,
                        sweep_wick_strength=lower_wick_strength,
                        reclaim_detected=True,
                    ),
                )

        if swing_high is not None:
            reclaimed_below = latest.close < swing_high
            swept_above = latest.high > swing_high
            if swept_above and reclaimed_below and upper_wick_strength > 0.4:
                confidence = 25 + 20 + 15 + 10
                return SetupResult(
                    timestamp=latest.timestamp,
                    instrument=latest.instrument,
                    setup_type=SetupType.LIQUIDITY_SWEEP,
                    setup_direction="BEARISH",
                    confidence=min(70, confidence),
                    context={"swing_level": swing_high},
                    reason="Bearish liquidity sweep above swing high with rejection wick",
                    diagnostics=build_setup_diagnostics(
                        structure_break_detected=True,
                        swing_level_test=True,
                        structure_intact=True,
                        liquidity_sweep_detected=True,
                        sweep_wick_strength=upper_wick_strength,
                        reclaim_detected=True,
                    ),
                )
        return None

    def _evaluate_failed_breakout(
        self,
        *,
        latest: Candle,
        previous: Candle | None,
        swing_high: float | None,
        swing_low: float | None,
    ) -> SetupResult | None:
        if previous is None:
            return None

        if swing_high is not None:
            broke_above = latest.high > swing_high or previous.high > swing_high
            close_back_inside = latest.close < swing_high
            if broke_above and close_back_inside:
                previous_test = previous.high >= swing_high or (
                    abs(previous.close - swing_high) / previous.close < NEAR_LEVEL_THRESHOLD
                )
                if not previous_test:
                    return None
                body_ok = body_strength_percent(latest) > 40
                confidence = 25 + 20
                confidence += 10 if previous_test else 0
                confidence += 10 if body_ok else 0
                return SetupResult(
                    timestamp=latest.timestamp,
                    instrument=latest.instrument,
                    setup_type=SetupType.FAILED_BREAKOUT,
                    setup_direction="BEARISH",
                    confidence=min(70, confidence),
                    context={"swing_level": swing_high},
                    reason="Bullish breakout failed at swing high, rejection observed",
                    diagnostics=build_setup_diagnostics(
                        structure_break_detected=True,
                        swing_level_test=True,
                        failed_breakout=True,
                        rejection_detected=True,
                        close_back_inside=True,
                    ),
                )

        if swing_low is not None:
            broke_below = latest.low < swing_low or previous.low < swing_low
            close_back_inside = latest.close > swing_low
            if broke_below and close_back_inside:
                previous_test = previous.low <= swing_low or (
                    abs(previous.close - swing_low) / previous.close < NEAR_LEVEL_THRESHOLD
                )
                if not previous_test:
                    return None
                body_ok = body_strength_percent(latest) > 40
                confidence = 25 + 20
                confidence += 10 if previous_test else 0
                confidence += 10 if body_ok else 0
                return SetupResult(
                    timestamp=latest.timestamp,
                    instrument=latest.instrument,
                    setup_type=SetupType.FAILED_BREAKOUT,
                    setup_direction="BULLISH",
                    confidence=min(70, confidence),
                    context={"swing_level": swing_low},
                    reason="Bearish breakout failed at swing low, price reversed inside range",
                    diagnostics=build_setup_diagnostics(
                        structure_break_detected=True,
                        swing_level_test=True,
                        failed_breakout=True,
                        rejection_detected=True,
                        close_back_inside=True,
                    ),
                )
        return None

    def _evaluate_bullish_confirmed(
        self,
        *,
        latest: Candle,
        previous: Candle | None,
        swing_high: float | None,
        latest_vwap: float,
        regime_result: RegimeResult,
        candle_count: int,
    ) -> SetupResult | None:
        if swing_high is None or previous is None or candle_count < 11:
            return None
        close_beyond = latest.close > swing_high
        near_previous = abs(previous.close - swing_high) / previous.close < NEAR_LEVEL_THRESHOLD
        previous_level_test = previous.close <= swing_high or near_previous
        vwap_aligned = latest.close > latest_vwap
        regime_aligned = regime_result.direction == "BULLISH" or (
            regime_result.regime in {"TREND_CONFIRMED", "TREND_EMERGING"} and regime_result.direction == "BULLISH"
        )
        body_confirmed = body_strength_percent(latest) > 45
        if not (close_beyond and previous_level_test and vwap_aligned and regime_aligned and body_confirmed):
            return None

        confidence = 0
        confidence += 25
        confidence += 15 if vwap_aligned else 0
        confidence += 15 if regime_aligned else 0
        confidence += 10 if body_confirmed else 0
        confidence += 10 if previous_level_test else 0

        return SetupResult(
            timestamp=latest.timestamp,
            instrument=latest.instrument,
            setup_type=SetupType.BREAKOUT_CONFIRMED,
            setup_direction="BULLISH",
            confidence=min(80, confidence),
            context={"swing_level": swing_high, "vwap": latest_vwap},
            reason="Bullish breakout confirmed with close above swing high and VWAP support",
            diagnostics=build_setup_diagnostics(
                structure_break_detected=True,
                swing_level_test=near_previous,
                close_beyond_swing_level=True,
                vwap_aligned=vwap_aligned,
                body_strength_confirmed=body_confirmed,
            ),
        )

    def _evaluate_bearish_confirmed(
        self,
        *,
        latest: Candle,
        previous: Candle | None,
        swing_low: float | None,
        latest_vwap: float,
        regime_result: RegimeResult,
        candle_count: int,
    ) -> SetupResult | None:
        if swing_low is None or previous is None or candle_count < 11:
            return None
        close_beyond = latest.close < swing_low
        near_previous = abs(previous.close - swing_low) / previous.close < NEAR_LEVEL_THRESHOLD
        previous_level_test = previous.close >= swing_low or near_previous
        vwap_aligned = latest.close < latest_vwap
        regime_aligned = regime_result.direction == "BEARISH" or (
            regime_result.regime in {"TREND_CONFIRMED", "TREND_EMERGING"} and regime_result.direction == "BEARISH"
        )
        body_confirmed = body_strength_percent(latest) > 45
        if not (close_beyond and previous_level_test and vwap_aligned and regime_aligned and body_confirmed):
            return None

        confidence = 0
        confidence += 25
        confidence += 15 if vwap_aligned else 0
        confidence += 15 if regime_aligned else 0
        confidence += 10 if body_confirmed else 0
        confidence += 10 if previous_level_test else 0

        return SetupResult(
            timestamp=latest.timestamp,
            instrument=latest.instrument,
            setup_type=SetupType.BREAKOUT_CONFIRMED,
            setup_direction="BEARISH",
            confidence=min(80, confidence),
            context={"swing_level": swing_low, "vwap": latest_vwap},
            reason="Bearish breakout confirmed with close below swing low and VWAP pressure",
            diagnostics=build_setup_diagnostics(
                structure_break_detected=True,
                swing_level_test=near_previous,
                close_beyond_swing_level=True,
                vwap_aligned=vwap_aligned,
                body_strength_confirmed=body_confirmed,
            ),
        )

    def _evaluate_bullish_attempt(
        self,
        *,
        latest: Candle,
        swing_high: float | None,
        latest_vwap: float,
        regime_result: RegimeResult,
    ) -> SetupResult | None:
        if swing_high is None:
            return None
        near_level = abs(latest.close - swing_high) / latest.close < NEAR_LEVEL_THRESHOLD
        structure_break = latest.high >= swing_high
        near_vwap = abs(latest.close - latest_vwap) / latest.close < NEAR_LEVEL_THRESHOLD
        vwap_ok = latest.close >= latest_vwap or near_vwap
        regime_aligned = regime_result.direction == "BULLISH" or regime_result.regime == "TREND_EMERGING"
        if not ((near_level or structure_break) and vwap_ok and regime_aligned):
            return None

        confidence = 0
        confidence += 20 if near_level else 0
        confidence += 15 if structure_break else 0
        confidence += 10 if regime_aligned else 0
        confidence += 5 if body_strength_percent(latest) > 50 else 0

        return SetupResult(
            timestamp=latest.timestamp,
            instrument=latest.instrument,
            setup_type=SetupType.BREAKOUT_ATTEMPT,
            setup_direction="BULLISH",
            confidence=min(60, confidence),
            context={"swing_level": swing_high, "vwap": latest_vwap},
            reason="Bullish breakout attempt near swing high with VWAP support",
            diagnostics=build_setup_diagnostics(
                structure_break_detected=structure_break,
                swing_level_test=near_level,
                vwap_aligned=vwap_ok,
            ),
        )

    def _evaluate_bullish_pullback(
        self,
        *,
        latest: Candle,
        swing_low: float | None,
        latest_vwap: float,
        latest_ema20: float | None,
        regime_result: RegimeResult,
    ) -> SetupResult | None:
        trend_aligned = regime_result.direction == "BULLISH" and regime_result.regime in {
            "TREND_CONFIRMED",
            "TREND_EMERGING",
        }
        if not trend_aligned or swing_low is None:
            return None
        structure_intact = latest.close > swing_low
        if not structure_intact:
            return None

        vwap_zone = latest.close <= latest_vwap * 1.002
        ema_zone = latest_ema20 is not None and abs(latest.close - latest_ema20) / latest.close <= 0.002
        if not (vwap_zone or ema_zone):
            return None

        body_ok = body_strength_percent(latest) > 40
        confidence = 20 + 15 + 10
        confidence += 10 if body_ok else 0
        confidence += 5 if ema_zone else 0
        return SetupResult(
            timestamp=latest.timestamp,
            instrument=latest.instrument,
            setup_type=SetupType.PULLBACK,
            setup_direction="BULLISH",
            confidence=min(60, confidence),
            context={"vwap": latest_vwap, "ema20": latest_ema20, "swing_level": swing_low},
            reason="Bullish pullback toward VWAP within uptrend",
            diagnostics=build_setup_diagnostics(
                structure_break_detected=False,
                swing_level_test=False,
                vwap_aligned=vwap_zone,
                body_strength_confirmed=body_ok,
                pullback_detected=True,
                pullback_zone_vwap=vwap_zone,
                pullback_zone_ema=ema_zone,
                structure_intact=True,
            ),
        )

    def _evaluate_bearish_pullback(
        self,
        *,
        latest: Candle,
        swing_high: float | None,
        latest_vwap: float,
        latest_ema20: float | None,
        regime_result: RegimeResult,
    ) -> SetupResult | None:
        trend_aligned = regime_result.direction == "BEARISH" and regime_result.regime in {
            "TREND_CONFIRMED",
            "TREND_EMERGING",
        }
        if not trend_aligned or swing_high is None:
            return None
        structure_intact = latest.close < swing_high
        if not structure_intact:
            return None

        vwap_zone = latest.close >= latest_vwap * 0.998
        ema_zone = latest_ema20 is not None and abs(latest.close - latest_ema20) / latest.close <= 0.002
        if not (vwap_zone or ema_zone):
            return None

        body_ok = body_strength_percent(latest) > 40
        confidence = 20 + 15 + 10
        confidence += 10 if body_ok else 0
        confidence += 5 if ema_zone else 0
        return SetupResult(
            timestamp=latest.timestamp,
            instrument=latest.instrument,
            setup_type=SetupType.PULLBACK,
            setup_direction="BEARISH",
            confidence=min(60, confidence),
            context={"vwap": latest_vwap, "ema20": latest_ema20, "swing_level": swing_high},
            reason="Bearish pullback toward EMA20 within downtrend",
            diagnostics=build_setup_diagnostics(
                structure_break_detected=False,
                swing_level_test=False,
                vwap_aligned=vwap_zone,
                body_strength_confirmed=body_ok,
                pullback_detected=True,
                pullback_zone_vwap=vwap_zone,
                pullback_zone_ema=ema_zone,
                structure_intact=True,
            ),
        )

    def _evaluate_bullish_range_rejection(
        self,
        *,
        latest: Candle,
        swing_low: float | None,
        regime_result: RegimeResult,
    ) -> SetupResult | None:
        if regime_result.regime not in {"CHOP", "RANGE"} or swing_low is None:
            return None
        near_level = abs(latest.close - swing_low) / latest.close < NEAR_LEVEL_THRESHOLD
        level_test = latest.low <= swing_low or near_level
        if not level_test:
            return None
        lower_wick = min(latest.open, latest.close) > latest.low
        rejection = latest.close > latest.open or lower_wick
        structure_intact = latest.close > swing_low
        if not (rejection and structure_intact):
            return None
        confidence = 20 + 20 + 10
        confidence += 10 if regime_result.regime == "RANGE" else 5
        return SetupResult(
            timestamp=latest.timestamp,
            instrument=latest.instrument,
            setup_type=SetupType.RANGE_REJECTION,
            setup_direction="BULLISH",
            confidence=min(60, confidence),
            context={"swing_level": swing_low},
            reason="Bullish rejection at range low",
            diagnostics=build_setup_diagnostics(
                structure_break_detected=False,
                swing_level_test=True,
                structure_intact=True,
                range_rejection_detected=True,
                rejection_wick_present=lower_wick,
            ),
        )

    def _evaluate_bearish_range_rejection(
        self,
        *,
        latest: Candle,
        swing_high: float | None,
        regime_result: RegimeResult,
    ) -> SetupResult | None:
        if regime_result.regime not in {"CHOP", "RANGE"} or swing_high is None:
            return None
        near_level = abs(latest.close - swing_high) / latest.close < NEAR_LEVEL_THRESHOLD
        level_test = latest.high >= swing_high or near_level
        if not level_test:
            return None
        upper_wick = latest.high > max(latest.open, latest.close)
        rejection = latest.close < latest.open or upper_wick
        structure_intact = latest.close < swing_high
        if not (rejection and structure_intact):
            return None
        confidence = 20 + 20 + 10
        confidence += 10 if regime_result.regime == "RANGE" else 5
        return SetupResult(
            timestamp=latest.timestamp,
            instrument=latest.instrument,
            setup_type=SetupType.RANGE_REJECTION,
            setup_direction="BEARISH",
            confidence=min(60, confidence),
            context={"swing_level": swing_high},
            reason="Bearish rejection at range high",
            diagnostics=build_setup_diagnostics(
                structure_break_detected=False,
                swing_level_test=True,
                structure_intact=True,
                range_rejection_detected=True,
                rejection_wick_present=upper_wick,
            ),
        )

    def _evaluate_bearish_attempt(
        self,
        *,
        latest: Candle,
        swing_low: float | None,
        latest_vwap: float,
        regime_result: RegimeResult,
    ) -> SetupResult | None:
        if swing_low is None:
            return None
        near_level = abs(latest.close - swing_low) / latest.close < NEAR_LEVEL_THRESHOLD
        structure_break = latest.low <= swing_low
        near_vwap = abs(latest.close - latest_vwap) / latest.close < NEAR_LEVEL_THRESHOLD
        vwap_ok = latest.close <= latest_vwap or near_vwap
        regime_aligned = regime_result.direction == "BEARISH" or regime_result.regime == "TREND_EMERGING"
        if not ((near_level or structure_break) and vwap_ok and regime_aligned):
            return None

        confidence = 0
        confidence += 20 if near_level else 0
        confidence += 15 if structure_break else 0
        confidence += 10 if regime_aligned else 0
        confidence += 5 if body_strength_percent(latest) > 50 else 0

        return SetupResult(
            timestamp=latest.timestamp,
            instrument=latest.instrument,
            setup_type=SetupType.BREAKOUT_ATTEMPT,
            setup_direction="BEARISH",
            confidence=min(60, confidence),
            context={"swing_level": swing_low, "vwap": latest_vwap},
            reason="Bearish breakout attempt near swing low with downward pressure",
            diagnostics=build_setup_diagnostics(
                structure_break_detected=structure_break,
                swing_level_test=near_level,
                vwap_aligned=vwap_ok,
            ),
        )
