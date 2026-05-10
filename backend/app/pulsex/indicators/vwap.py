"""VWAP indicator helpers for PulseX Phase 1."""

from __future__ import annotations

from backend.app.pulsex.data.candle_model import Candle


def running_session_vwap(candles: list[Candle]) -> list[float]:
    """Compute running session VWAP using close*volume approximation."""
    if not candles:
        return []

    cumulative_price_volume = 0.0
    cumulative_volume = 0
    vwap_values: list[float] = []

    for candle in candles:
        cumulative_price_volume += candle.close * candle.volume
        cumulative_volume += candle.volume
        if cumulative_volume == 0:
            vwap_values.append(candle.close)
        else:
            vwap_values.append(cumulative_price_volume / cumulative_volume)
    return vwap_values


def latest_session_vwap(candles: list[Candle]) -> float | None:
    """Return the latest VWAP value, or None for empty input."""
    if not candles:
        return None
    return running_session_vwap(candles)[-1]
