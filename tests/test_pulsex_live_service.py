"""Tests for PulseX live adapter interface."""

from datetime import datetime, timedelta, timezone

import pytest

from backend.app.pulsex.services.pulsex_live_service import (
    KiteTickSource,
    LiveModeConfig,
    MockTickSource,
    build_live_tick_source,
)


class _FakeKiteClient:
    def __init__(self, rows: list[dict[str, object]]) -> None:
        self._rows = rows
        self._idx = 0

    def ltp(self, _: list[str]) -> dict[str, dict[str, object]]:
        if self._idx >= len(self._rows):
            return {"NSE:NIFTY 50": {}}
        row = self._rows[self._idx]
        self._idx += 1
        return {"NSE:NIFTY 50": row}


class _FakeProvider:
    def __init__(self, rows: list[dict[str, object]]) -> None:
        self.client = _FakeKiteClient(rows)


def test_mock_tick_source_returns_ticks_without_credentials() -> None:
    """Mock mode should emit deterministic ticks safely."""
    source = MockTickSource(instrument="NIFTY", base_price=100.0)
    tick_a = source.get_next_tick()
    tick_b = source.get_next_tick()
    assert tick_a.instrument == "NIFTY"
    assert tick_a.source == "live_mock"
    assert tick_b.price != tick_a.price


def test_kite_mode_requires_access_token() -> None:
    """Kite mode should fail safely when token is missing."""
    with pytest.raises(ValueError, match="kite access token missing"):
        KiteTickSource(instrument="NIFTY", access_token=None)


def test_build_live_tick_source_selects_mock_by_default() -> None:
    """Factory should build mock source when mode is mock."""
    source = build_live_tick_source(LiveModeConfig(mode="mock", instrument="NIFTY"))
    assert isinstance(source, MockTickSource)


def test_build_live_tick_source_rejects_unsupported_mode() -> None:
    """Factory should reject unknown live modes."""
    with pytest.raises(ValueError, match="unsupported live mode"):
        build_live_tick_source(LiveModeConfig(mode="paper"))


def test_kite_tick_source_normalizes_timestamp_and_price() -> None:
    now = datetime(2026, 5, 10, 9, 16, tzinfo=timezone(timedelta(hours=5, minutes=30)))
    provider = _FakeProvider([{"last_price": 25123.4, "timestamp": now, "volume": 7}])
    source = KiteTickSource(
        instrument="NIFTY",
        access_token="x",
        provider=provider,
        now_fn=lambda: now,
    )
    tick = source.get_next_tick()
    assert tick is not None
    assert tick.instrument == "NIFTY"
    assert tick.price == 25123.4
    assert tick.volume == 7
    assert tick.source == "live_kite"
    assert tick.timestamp == now


def test_kite_tick_source_returns_none_for_stale_or_missing_rows() -> None:
    t0 = datetime(2026, 5, 10, 9, 16, tzinfo=timezone(timedelta(hours=5, minutes=30)))
    provider = _FakeProvider(
        [
            {"last_price": 25000.0, "timestamp": t0, "volume": 1},
            {"last_price": 25001.0, "timestamp": t0, "volume": 2},
            {},
        ]
    )
    source = KiteTickSource(instrument="NIFTY", access_token="x", provider=provider, now_fn=lambda: t0)
    assert source.get_next_tick() is not None
    assert source.get_next_tick() is None
    assert source.get_next_tick() is None
