"""Market-structure and body-strength helpers for PulseX Phase 1."""

from __future__ import annotations

from backend.app.pulsex.data.candle_model import Candle


def body_strength_percent(candle: Candle) -> float:
    """Return candle body size as a percentage of candle range."""
    total_range = candle.high - candle.low
    if total_range <= 0:
        return 0.0
    body = abs(candle.close - candle.open)
    return (body / total_range) * 100.0


def recent_swing_high(candles: list[Candle], lookback: int = 10) -> float | None:
    """Return highest high in lookback window excluding the latest candle."""
    if lookback <= 0:
        raise ValueError("lookback must be positive")
    if len(candles) < 2:
        return None
    window = candles[-(lookback + 1) : -1]
    if not window:
        return None
    return max(candle.high for candle in window)


def recent_swing_low(candles: list[Candle], lookback: int = 10) -> float | None:
    """Return lowest low in lookback window excluding the latest candle."""
    if lookback <= 0:
        raise ValueError("lookback must be positive")
    if len(candles) < 2:
        return None
    window = candles[-(lookback + 1) : -1]
    if not window:
        return None
    return min(candle.low for candle in window)


def vwap_cross_count_last_n(candles: list[Candle], vwap_values: list[float], n: int = 10) -> int:
    """Count candles touching/crossing VWAP over the last n candles."""
    if n <= 0:
        raise ValueError("n must be positive")
    if len(candles) != len(vwap_values):
        raise ValueError("candles and vwap_values must have equal length")

    recent_candles = candles[-n:]
    recent_vwap = vwap_values[-n:]
    count = 0
    for candle, vwap_value in zip(recent_candles, recent_vwap):
        if candle.low <= vwap_value <= candle.high:
            count += 1
    return count
