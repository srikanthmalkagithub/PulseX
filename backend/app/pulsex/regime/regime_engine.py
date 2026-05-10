"""Regime classification engine for PulseX Phase 1."""

from __future__ import annotations

from datetime import datetime
from zoneinfo import ZoneInfo

from backend.app.pulsex.data.candle_model import Candle
from backend.app.pulsex.regime.hysteresis import RegimeHysteresis
from backend.app.pulsex.regime.regime_model import RegimeResult, RegimeScoreResult
from backend.app.pulsex.regime.regime_scoring import calculate_regime_scores

IST = ZoneInfo("Asia/Kolkata")
SESSION_OPEN_HOUR = 9
SESSION_OPEN_MINUTE = 15
SESSION_CLOSE_HOUR = 15
SESSION_CLOSE_MINUTE = 30


def _minutes_since_session_open(timestamp: datetime) -> int:
    local_time = timestamp.astimezone(IST)
    open_time = local_time.replace(
        hour=SESSION_OPEN_HOUR,
        minute=SESSION_OPEN_MINUTE,
        second=0,
        microsecond=0,
    )
    return int((local_time - open_time).total_seconds() // 60)


def classify_raw_regime(score: RegimeScoreResult, completed_candles: int, timestamp: datetime) -> tuple[str, str]:
    """Classify raw regime from deterministic scores and opening gates."""
    if completed_candles < 20 or _minutes_since_session_open(timestamp) < 10:
        return "OPENING_NOISE", "NEUTRAL"
    if score.chop >= 65:
        return "CHOP", "NEUTRAL"
    if score.bull_trend >= 75:
        return "TREND_CONFIRMED", "BULLISH"
    if score.bear_trend >= 75:
        return "TREND_CONFIRMED", "BEARISH"
    if score.bull_trend >= 55:
        return "TREND_EMERGING", "BULLISH"
    if score.bear_trend >= 55:
        return "TREND_EMERGING", "BEARISH"
    return "RANGE", "NEUTRAL"


def _market_session_phase(timestamp: datetime) -> str:
    local_time = timestamp.astimezone(IST)
    open_time = local_time.replace(
        hour=SESSION_OPEN_HOUR,
        minute=SESSION_OPEN_MINUTE,
        second=0,
        microsecond=0,
    )
    close_time = local_time.replace(
        hour=SESSION_CLOSE_HOUR,
        minute=SESSION_CLOSE_MINUTE,
        second=0,
        microsecond=0,
    )
    if local_time < open_time:
        return "PRE_OPEN"
    if local_time < open_time.replace(minute=open_time.minute + 10):
        return "OPENING"
    if local_time <= close_time:
        return "ACTIVE"
    return "POST_CLOSE"


def _confidence_from_regime(regime: str, score: RegimeScoreResult) -> int:
    if regime in {"TREND_CONFIRMED", "TREND_EMERGING"}:
        return max(score.bull_trend, score.bear_trend)
    if regime == "CHOP":
        return score.chop
    if regime == "OPENING_NOISE":
        return 40
    return max(30, max(score.bull_trend, score.bear_trend, score.chop))


def _behaviors(regime: str) -> tuple[list[str], list[str]]:
    if regime == "TREND_CONFIRMED":
        return (["monitor_trend_continuation", "observe_pullback_quality"], ["high_churn_assumptions"])
    if regime == "TREND_EMERGING":
        return (["monitor_breakout_follow_through"], ["counter_trend_bias"])
    if regime == "CHOP":
        return (["range_observation", "volatility_monitoring"], ["trend_assumptions"])
    if regime == "OPENING_NOISE":
        return (["wait_for_structure"], ["strong_directional_assumptions"])
    return (["range_observation"], ["trend_confirmation_assumptions"])


class RegimeEngine:
    """Scores candles and emits stable regime with 2-candle hysteresis."""

    def __init__(self, instrument: str, hysteresis_confirmation_candles: int = 2) -> None:
        self._instrument = instrument
        self._hysteresis = RegimeHysteresis(confirmation_candles=hysteresis_confirmation_candles)

    def evaluate(self, candles: list[Candle]) -> RegimeResult:
        """Evaluate the latest completed candle into a stable RegimeResult."""
        if not candles:
            raise ValueError("at least one candle is required")
        latest = candles[-1]
        if latest.instrument != self._instrument:
            raise ValueError("candle instrument does not match engine instrument")

        score = calculate_regime_scores(candles)
        raw_regime, raw_direction = classify_raw_regime(score, completed_candles=len(candles), timestamp=latest.timestamp)
        stable_regime = self._hysteresis.update(raw_regime)
        stable_direction = raw_direction if stable_regime == raw_regime else "NEUTRAL"

        allowed, blocked = _behaviors(stable_regime)
        scores = {
            "bull_trend": score.bull_trend,
            "bear_trend": score.bear_trend,
            "chop": score.chop,
        }
        reason = (
            f"raw={raw_regime}, stable={stable_regime}, "
            f"bull={score.bull_trend}, bear={score.bear_trend}, chop={score.chop}"
        )
        diagnostics = {
            **score.diagnostics,
            "raw_regime": raw_regime,
            "raw_direction": raw_direction,
            "stable_regime": stable_regime,
            "stable_direction": stable_direction,
            "candle_count": len(candles),
            "last_candle_time": latest.timestamp.isoformat(),
            "snapshot_age_seconds": 0,
            "vwap_available": len(candles) >= 1,
            "ema_available": len(candles) >= 50,
            "insufficient_data": len(candles) < 20,
            "stale_data": False,
            "market_session_phase": _market_session_phase(latest.timestamp),
        }
        return RegimeResult(
            timestamp=latest.timestamp,
            instrument=self._instrument,
            regime=stable_regime,
            direction=stable_direction,
            confidence=_confidence_from_regime(stable_regime, score),
            scores=scores,
            allowed_behaviors=allowed,
            blocked_behaviors=blocked,
            reason=reason,
            diagnostics=diagnostics,
        )
