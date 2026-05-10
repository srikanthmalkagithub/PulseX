"""Deterministic regime scoring for PulseX Phase 1."""

from __future__ import annotations

from backend.app.pulsex.data.candle_model import Candle
from backend.app.pulsex.indicators.ema import ema
from backend.app.pulsex.indicators.structure import (
    body_strength_percent,
    recent_swing_high,
    recent_swing_low,
    vwap_cross_count_last_n,
)
from backend.app.pulsex.indicators.vwap import running_session_vwap
from backend.app.pulsex.regime.regime_model import RegimeScoreResult


def _ema_slope_positive(series: list[float]) -> bool:
    return len(series) >= 3 and series[-1] > series[-2] > series[-3]


def _ema_slope_negative(series: list[float]) -> bool:
    return len(series) >= 3 and series[-1] < series[-2] < series[-3]


def _higher_high_higher_low(candles: list[Candle]) -> bool:
    if len(candles) < 3:
        return False
    a, b, c = candles[-3], candles[-2], candles[-1]
    return c.high > b.high > a.high and c.low > b.low > a.low


def _lower_high_lower_low(candles: list[Candle]) -> bool:
    if len(candles) < 3:
        return False
    a, b, c = candles[-3], candles[-2], candles[-1]
    return c.high < b.high < a.high and c.low < b.low < a.low


def _close_inside_recent_range(candles: list[Candle], lookback: int = 10) -> bool:
    if len(candles) < 2:
        return True
    swing_high = recent_swing_high(candles, lookback=lookback)
    swing_low = recent_swing_low(candles, lookback=lookback)
    if swing_high is None or swing_low is None:
        return True
    latest_close = candles[-1].close
    return swing_low <= latest_close <= swing_high


def calculate_regime_scores(candles: list[Candle]) -> RegimeScoreResult:
    """Calculate locked bull/bear/chop scores using only current history."""
    if not candles:
        return RegimeScoreResult(
            bull_trend=0,
            bear_trend=0,
            chop=0,
            diagnostics={"insufficient_data": True},
        )

    closes = [c.close for c in candles]
    ema20_series = ema(closes, period=20)
    ema50_series = ema(closes, period=50)
    vwap_series = running_session_vwap(candles)

    latest = candles[-1]
    latest_ema20 = ema20_series[-1]
    latest_ema50 = ema50_series[-1]
    latest_vwap = vwap_series[-1]
    latest_body_strength = body_strength_percent(latest)
    recent_bodies = [body_strength_percent(candle) for candle in candles[-10:]]

    swing_high = recent_swing_high(candles, lookback=10)
    swing_low = recent_swing_low(candles, lookback=10)

    bull_score = 0
    bear_score = 0
    chop_score = 0

    bull_flags = {
        "close_above_vwap": latest.close > latest_vwap,
        "ema20_above_ema50": latest_ema20 > latest_ema50,
        "ema20_slope_positive_3": _ema_slope_positive(ema20_series),
        "ema50_slope_positive_3": _ema_slope_positive(ema50_series),
        "higher_high_higher_low": _higher_high_higher_low(candles),
        "breaks_recent_swing_high": swing_high is not None and latest.close > swing_high,
        "bullish_body_strength": latest_body_strength > 55 and latest.close > latest.open,
    }

    bear_flags = {
        "close_below_vwap": latest.close < latest_vwap,
        "ema20_below_ema50": latest_ema20 < latest_ema50,
        "ema20_slope_negative_3": _ema_slope_negative(ema20_series),
        "ema50_slope_negative_3": _ema_slope_negative(ema50_series),
        "lower_high_lower_low": _lower_high_lower_low(candles),
        "breaks_recent_swing_low": swing_low is not None and latest.close < swing_low,
        "bearish_body_strength": latest_body_strength > 55 and latest.close < latest.open,
    }

    if bull_flags["close_above_vwap"]:
        bull_score += 20
    if bull_flags["ema20_above_ema50"]:
        bull_score += 20
    if bull_flags["ema20_slope_positive_3"]:
        bull_score += 10
    if bull_flags["ema50_slope_positive_3"]:
        bull_score += 10
    if bull_flags["higher_high_higher_low"]:
        bull_score += 15
    if bull_flags["breaks_recent_swing_high"]:
        bull_score += 15
    if bull_flags["bullish_body_strength"]:
        bull_score += 10

    if bear_flags["close_below_vwap"]:
        bear_score += 20
    if bear_flags["ema20_below_ema50"]:
        bear_score += 20
    if bear_flags["ema20_slope_negative_3"]:
        bear_score += 10
    if bear_flags["ema50_slope_negative_3"]:
        bear_score += 10
    if bear_flags["lower_high_lower_low"]:
        bear_score += 15
    if bear_flags["breaks_recent_swing_low"]:
        bear_score += 15
    if bear_flags["bearish_body_strength"]:
        bear_score += 10

    ema_compression = abs(latest_ema20 - latest_ema50) / latest.close if latest.close else 0.0
    vwap_cross_count = vwap_cross_count_last_n(candles, vwap_series, n=10)
    weak_body_count = sum(1 for strength in recent_bodies if strength < 35)
    close_inside_range = _close_inside_recent_range(candles, lookback=10)

    chop_flags = {
        "ema_compressed": ema_compression < 0.0008,
        "vwap_cross_count_5_or_more": vwap_cross_count >= 5,
        "weak_body_count_5_or_more": weak_body_count >= 5,
        "close_inside_recent_range": close_inside_range,
        "both_trend_scores_below_45": bull_score < 45 and bear_score < 45,
    }

    if chop_flags["ema_compressed"]:
        chop_score += 25
    if chop_flags["vwap_cross_count_5_or_more"]:
        chop_score += 25
    if chop_flags["weak_body_count_5_or_more"]:
        chop_score += 20
    if chop_flags["close_inside_recent_range"]:
        chop_score += 15
    if chop_flags["both_trend_scores_below_45"]:
        chop_score += 15

    diagnostics = {
        "bull_flags": bull_flags,
        "bear_flags": bear_flags,
        "chop_flags": chop_flags,
        "ema20": latest_ema20,
        "ema50": latest_ema50,
        "vwap": latest_vwap,
        "ema_compression": ema_compression,
        "vwap_cross_count_last_10": vwap_cross_count,
        "weak_body_count_last_10": weak_body_count,
        "latest_body_strength": latest_body_strength,
        "swing_high_10": swing_high,
        "swing_low_10": swing_low,
        "insufficient_data": len(candles) < 10,
    }

    return RegimeScoreResult(
        bull_trend=min(100, bull_score),
        bear_trend=min(100, bear_score),
        chop=min(100, chop_score),
        diagnostics=diagnostics,
    )
