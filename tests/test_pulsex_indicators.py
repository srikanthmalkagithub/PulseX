"""Tests for PulseX Phase 1 indicator helpers."""

from datetime import datetime

import pytest

from backend.app.pulsex.data.candle_model import Candle
from backend.app.pulsex.indicators.ema import ema, latest_ema
from backend.app.pulsex.indicators.structure import (
    body_strength_percent,
    recent_swing_high,
    recent_swing_low,
    vwap_cross_count_last_n,
)
from backend.app.pulsex.indicators.vwap import latest_session_vwap, running_session_vwap


def _make_candle(ts: str, open_: float, high: float, low: float, close: float, volume: int) -> Candle:
    return Candle(
        timestamp=datetime.fromisoformat(ts),
        instrument="NIFTY",
        open=open_,
        high=high,
        low=low,
        close=close,
        volume=volume,
    )


def test_ema_series_is_deterministic() -> None:
    """EMA should produce stable values for fixed input."""
    values = [10.0, 11.0, 12.0, 13.0]
    series = ema(values, period=3)
    assert series == pytest.approx([10.0, 10.5, 11.25, 12.125])
    assert latest_ema(values, period=3) == pytest.approx(12.125)


def test_ema_rejects_non_positive_period() -> None:
    """EMA should reject invalid period values."""
    with pytest.raises(ValueError, match="positive"):
        ema([1.0, 2.0], period=0)


def test_running_session_vwap_uses_cumulative_price_volume() -> None:
    """VWAP should update cumulatively across candles."""
    candles = [
        _make_candle("2026-04-24T09:15:00+05:30", 100, 102, 99, 101, 10),
        _make_candle("2026-04-24T09:16:00+05:30", 101, 103, 100, 102, 20),
        _make_candle("2026-04-24T09:17:00+05:30", 102, 104, 101, 103, 30),
    ]
    result = running_session_vwap(candles)
    assert result == pytest.approx([101.0, 101.6666667, 102.3333333], rel=1e-6)
    assert latest_session_vwap(candles) == pytest.approx(102.3333333, rel=1e-6)


def test_body_strength_percent_handles_range_and_flat_candles() -> None:
    """Body strength should be 0 for flat candle and scaled for normal range."""
    normal = _make_candle("2026-04-24T09:18:00+05:30", 100, 110, 90, 108, 15)
    flat = _make_candle("2026-04-24T09:19:00+05:30", 100, 100, 100, 100, 12)
    assert body_strength_percent(normal) == pytest.approx(40.0)
    assert body_strength_percent(flat) == pytest.approx(0.0)


def test_recent_swing_helpers_exclude_latest_candle() -> None:
    """Recent swing high/low should be based on history, excluding current candle."""
    candles = [
        _make_candle("2026-04-24T09:15:00+05:30", 100, 105, 99, 104, 10),
        _make_candle("2026-04-24T09:16:00+05:30", 104, 106, 101, 105, 10),
        _make_candle("2026-04-24T09:17:00+05:30", 105, 108, 103, 107, 10),
        _make_candle("2026-04-24T09:18:00+05:30", 107, 120, 80, 81, 10),
    ]
    assert recent_swing_high(candles, lookback=3) == 108
    assert recent_swing_low(candles, lookback=3) == 99


def test_vwap_cross_count_counts_touches_in_recent_window() -> None:
    """VWAP cross count should reflect only the most recent n candles."""
    candles = [
        _make_candle("2026-04-24T09:15:00+05:30", 100, 103, 99, 102, 10),
        _make_candle("2026-04-24T09:16:00+05:30", 102, 104, 101, 103, 10),
        _make_candle("2026-04-24T09:17:00+05:30", 103, 105, 102, 104, 10),
        _make_candle("2026-04-24T09:18:00+05:30", 104, 106, 103, 105, 10),
    ]
    vwap_values = [100.5, 103.5, 101.0, 105.5]
    assert vwap_cross_count_last_n(candles, vwap_values, n=3) == 2
