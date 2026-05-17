"""Tests for PulseX live loop orchestration (M17)."""

from __future__ import annotations

import json
import threading
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

from backend.app.pulsex.data.tick_model import Tick
from backend.app.pulsex.services.pulsex_live_runner_service import (
    LiveRunnerConfig,
    PulseXLiveRunnerService,
)
from backend.app.pulsex.services.pulsex_snapshot_service import companion_chart_path

TEST_TMP_DIR = Path("logs/test_tmp")
IST = timezone(timedelta(hours=5, minutes=30))


class _FakeTickSource:
    def __init__(self, events: list[Tick | None | Exception]) -> None:
        self._events = events
        self._idx = 0
        self._lock = threading.Lock()

    def get_next_tick(self) -> Tick | None:
        with self._lock:
            if self._idx >= len(self._events):
                return None
            event = self._events[self._idx]
            self._idx += 1
        if isinstance(event, Exception):
            raise event
        return event


def _wait_until(predicate, timeout_s: float = 2.0) -> bool:
    deadline = time.time() + timeout_s
    while time.time() < deadline:
        if predicate():
            return True
        time.sleep(0.02)
    return False


def test_live_runner_emits_sealed_candle_and_writes_snapshot_chart() -> None:
    t0 = datetime(2026, 5, 10, 9, 15, 5, tzinfo=IST)
    t1 = datetime(2026, 5, 10, 9, 16, 0, tzinfo=IST)
    source = _FakeTickSource(
        [
            Tick(timestamp=t0, instrument="NIFTY", price=100.0, volume=1, source="live_test"),
            Tick(timestamp=t1, instrument="NIFTY", price=101.0, volume=1, source="live_test"),
        ]
    )
    out = TEST_TMP_DIR / "live_runner_snapshot.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    if out.exists():
        out.unlink()
    chart_out = companion_chart_path(out)
    if chart_out.exists():
        chart_out.unlink()

    runner = PulseXLiveRunnerService(
        source=source,
        config=LiveRunnerConfig(
            instrument="NIFTY",
            output_path=out,
            poll_interval_seconds=0.01,
            stale_tick_threshold_seconds=5,
            heartbeat_log_seconds=1,
        ),
    )
    runner.start()
    assert _wait_until(lambda: runner.get_health()["live_sealed_candles_seen"] >= 1)
    runner.stop()

    assert out.exists()
    assert chart_out.exists()
    snapshot = json.loads(out.read_text(encoding="utf-8"))
    diagnostics = snapshot.get("diagnostics", {})
    assert diagnostics.get("live_ticks_seen", 0) >= 2
    assert "live_tick_age_seconds" in diagnostics
    assert "stale_data" in diagnostics
    chart = json.loads(chart_out.read_text(encoding="utf-8"))
    assert chart["source"] == "pulsex_live"


def test_live_runner_survives_transient_source_error_and_stops_cleanly() -> None:
    t0 = datetime(2026, 5, 10, 9, 15, 10, tzinfo=IST)
    t1 = datetime(2026, 5, 10, 9, 16, 1, tzinfo=IST)
    source = _FakeTickSource(
        [
            RuntimeError("temporary kite error"),
            Tick(timestamp=t0, instrument="NIFTY", price=200.0, volume=1, source="live_test"),
            Tick(timestamp=t1, instrument="NIFTY", price=201.0, volume=1, source="live_test"),
        ]
    )
    out = TEST_TMP_DIR / "live_runner_retry_snapshot.json"
    if out.exists():
        out.unlink()
    runner = PulseXLiveRunnerService(
        source=source,
        config=LiveRunnerConfig(
            instrument="NIFTY",
            output_path=out,
            poll_interval_seconds=0.01,
            stale_tick_threshold_seconds=3,
            heartbeat_log_seconds=1,
            max_error_backoff_seconds=0.05,
        ),
    )
    runner.start()
    assert _wait_until(lambda: runner.get_health()["live_sealed_candles_seen"] >= 1)
    health = runner.get_health()
    assert health["live_ticks_seen"] >= 2
    assert health["live_last_error"] is not None
    runner.stop()
    assert not runner.is_running
