"""M9 — IST trading-day boundary for chart marker history reset."""

from __future__ import annotations

from datetime import datetime, timezone

from backend.app.pulsex.data.candle_model import Candle
from backend.app.pulsex.snapshots.chart_session import (
    CHART_SESSION_TZ,
    chart_marker_session_changed,
    chart_marker_session_key,
)


def _candle(ts: str) -> Candle:
    return Candle(
        timestamp=datetime.fromisoformat(ts),
        instrument="NIFTY",
        open=100.0,
        high=101.0,
        low=99.0,
        close=100.5,
        volume=1,
        source="replay",
    )


def test_session_key_uses_ist_calendar_date() -> None:
    # 2026-04-23 20:00 UTC = 2026-04-24 01:30 IST → calendar day 2026-04-24
    c = _candle("2026-04-23T20:00:00+00:00")
    assert chart_marker_session_key(c) == "2026-04-24"
    local = c.timestamp.astimezone(CHART_SESSION_TZ)
    assert local.date().isoformat() == "2026-04-24"


def test_session_changed_first_candle_never_resets() -> None:
    c = _candle("2026-04-24T09:15:00+05:30")
    key, reset = chart_marker_session_changed(None, c)
    assert key == "2026-04-24"
    assert reset is False


def test_session_changed_same_day_no_reset() -> None:
    prior = "2026-04-24"
    c = _candle("2026-04-24T15:30:00+05:30")
    key, reset = chart_marker_session_changed(prior, c)
    assert key == "2026-04-24"
    assert reset is False


def test_session_changed_new_ist_day_resets() -> None:
    prior = "2026-04-24"
    c = _candle("2026-04-25T09:15:00+05:30")
    key, reset = chart_marker_session_changed(prior, c)
    assert key == "2026-04-25"
    assert reset is True


def test_session_changed_midnight_boundary_ist() -> None:
    prior = "2026-04-24"
    # 2026-04-24 18:30 UTC = 2026-04-25 00:00 IST
    c2 = Candle(
        timestamp=datetime(2026, 4, 24, 18, 30, tzinfo=timezone.utc),
        instrument="NIFTY",
        open=100.0,
        high=101.0,
        low=99.0,
        close=100.5,
        volume=1,
        source="replay",
    )
    key, reset = chart_marker_session_changed(prior, c2)
    assert key == "2026-04-25"
    assert reset is True
