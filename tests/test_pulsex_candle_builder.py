"""Tests for PulseX Phase 1 data contracts."""

from datetime import datetime

import pytest

from backend.app.pulsex.data.candle_builder import OneMinuteCandleBuilder
from backend.app.pulsex.data.candle_model import Candle
from backend.app.pulsex.data.tick_model import Tick


def test_tick_to_dict_serializes_timezone_aware_timestamp() -> None:
    """Tick timestamps should be serialized in ISO format with timezone."""
    tick = Tick(
        timestamp=datetime.fromisoformat("2026-04-24T09:15:00+05:30"),
        instrument="NIFTY",
        price=24380.25,
        volume=10,
    )
    payload = tick.to_dict()
    assert payload["timestamp"] == "2026-04-24T09:15:00+05:30"
    assert payload["instrument"] == "NIFTY"
    assert payload["price"] == 24380.25
    assert payload["volume"] == 10


def test_tick_rejects_naive_timestamp() -> None:
    """Tick must reject timestamps without timezone info."""
    with pytest.raises(ValueError, match="timezone-aware"):
        Tick(
            timestamp=datetime(2026, 4, 24, 9, 15, 0),
            instrument="NIFTY",
            price=24380.25,
        )


def test_candle_to_dict_serializes_expected_fields() -> None:
    """Candle output should include deterministic schema fields."""
    candle = Candle(
        timestamp=datetime.fromisoformat("2026-04-24T09:16:00+05:30"),
        instrument="NIFTY",
        open=24380.0,
        high=24390.0,
        low=24370.0,
        close=24385.0,
        volume=150,
    )
    payload = candle.to_dict()
    assert payload == {
        "timestamp": "2026-04-24T09:16:00+05:30",
        "instrument": "NIFTY",
        "open": 24380.0,
        "high": 24390.0,
        "low": 24370.0,
        "close": 24385.0,
        "volume": 150,
        "source": "replay",
    }


def test_candle_rejects_invalid_ohlc_bounds() -> None:
    """Candle must reject open/close prices outside high-low range."""
    with pytest.raises(ValueError, match="open must be between low and high"):
        Candle(
            timestamp=datetime.fromisoformat("2026-04-24T09:17:00+05:30"),
            instrument="NIFTY",
            open=24400.0,
            high=24390.0,
            low=24370.0,
            close=24385.0,
        )


def test_candle_builder_aggregates_ticks_within_same_minute() -> None:
    """Ticks in one minute should update a single in-progress candle."""
    builder = OneMinuteCandleBuilder(instrument="NIFTY")
    ticks = [
        Tick(
            timestamp=datetime.fromisoformat("2026-04-24T09:15:01+05:30"),
            instrument="NIFTY",
            price=100.0,
            volume=10,
        ),
        Tick(
            timestamp=datetime.fromisoformat("2026-04-24T09:15:20+05:30"),
            instrument="NIFTY",
            price=103.0,
            volume=5,
        ),
        Tick(
            timestamp=datetime.fromisoformat("2026-04-24T09:15:40+05:30"),
            instrument="NIFTY",
            price=99.0,
            volume=3,
        ),
    ]

    for tick in ticks:
        assert builder.add_tick(tick) == []

    candles = builder.flush()
    assert len(candles) == 1
    candle = candles[0]
    assert candle.timestamp.isoformat() == "2026-04-24T09:15:00+05:30"
    assert candle.open == 100.0
    assert candle.high == 103.0
    assert candle.low == 99.0
    assert candle.close == 99.0
    assert candle.volume == 18


def test_candle_builder_emits_on_minute_boundary() -> None:
    """Crossing into the next minute should finalize only the prior minute."""
    builder = OneMinuteCandleBuilder(instrument="NIFTY")

    emitted = builder.add_tick(
        Tick(
            timestamp=datetime.fromisoformat("2026-04-24T09:15:59+05:30"),
            instrument="NIFTY",
            price=101.0,
            volume=2,
        )
    )
    assert emitted == []

    emitted = builder.add_tick(
        Tick(
            timestamp=datetime.fromisoformat("2026-04-24T09:16:00+05:30"),
            instrument="NIFTY",
            price=102.0,
            volume=4,
        )
    )
    assert len(emitted) == 1
    assert emitted[0].timestamp.isoformat() == "2026-04-24T09:15:00+05:30"
    assert emitted[0].close == 101.0
    assert emitted[0].volume == 2

    tail = builder.flush()
    assert len(tail) == 1
    assert tail[0].timestamp.isoformat() == "2026-04-24T09:16:00+05:30"
    assert tail[0].open == 102.0


def test_candle_builder_rejects_out_of_order_ticks() -> None:
    """Builder should reject ticks that move backwards in time."""
    builder = OneMinuteCandleBuilder(instrument="NIFTY")
    builder.add_tick(
        Tick(
            timestamp=datetime.fromisoformat("2026-04-24T09:16:00+05:30"),
            instrument="NIFTY",
            price=101.0,
        )
    )

    with pytest.raises(ValueError, match="out-of-order"):
        builder.add_tick(
            Tick(
                timestamp=datetime.fromisoformat("2026-04-24T09:15:59+05:30"),
                instrument="NIFTY",
                price=99.0,
            )
        )
