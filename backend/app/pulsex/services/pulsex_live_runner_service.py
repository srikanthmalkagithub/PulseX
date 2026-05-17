"""Live tick-to-pipeline orchestration for PulseX."""

from __future__ import annotations

import logging
import threading
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from backend.app.pulsex.data.candle_model import Candle
from backend.app.pulsex.data.tick_aggregator import TickToCandleAggregator
from backend.app.pulsex.pipeline.pulse_pipeline import PulsePipeline
from backend.app.pulsex.regime.regime_engine import RegimeEngine
from backend.app.pulsex.services.pulsex_live_service import LiveTickSource
from backend.app.pulsex.services.pulsex_snapshot_service import (
    DEFAULT_SNAPSHOT_OUTPUT,
    PulseXSnapshotService,
)

logger = logging.getLogger("pulsex.live")


@dataclass
class LiveRunnerConfig:
    instrument: str = "NIFTY"
    output_path: str | Path = DEFAULT_SNAPSHOT_OUTPUT
    poll_interval_seconds: float = 0.25
    stale_tick_threshold_seconds: int = 30
    heartbeat_log_seconds: int = 15
    max_error_backoff_seconds: float = 5.0


class PulseXLiveRunnerService:
    """Threaded live loop: tick -> sealed candle -> shared PulsePipeline step."""

    def __init__(
        self,
        *,
        source: LiveTickSource,
        config: LiveRunnerConfig | None = None,
        snapshot_service: PulseXSnapshotService | None = None,
    ) -> None:
        self._source = source
        self._config = config or LiveRunnerConfig()
        self._snapshot_service = snapshot_service or PulseXSnapshotService()
        self._pipeline = PulsePipeline(snapshot_service=self._snapshot_service)
        self._engine = RegimeEngine(instrument=self._config.instrument)
        self._aggregator = TickToCandleAggregator(instrument=self._config.instrument)
        self._history: list[Candle] = []
        self._stop_event = threading.Event()
        self._thread: threading.Thread | None = None
        self._lock = threading.Lock()
        self._last_tick_at: datetime | None = None
        self._last_candle_at: datetime | None = None
        self._last_heartbeat_at: datetime | None = None
        self._last_error: str | None = None
        self._ticks_seen = 0
        self._sealed_candles_seen = 0

    def start(self) -> None:
        with self._lock:
            if self._thread is not None and self._thread.is_alive():
                return
            self._stop_event.clear()
            self._thread = threading.Thread(target=self._run_loop, name="pulsex-live-runner", daemon=True)
            self._thread.start()
            logger.info("PulseX live runner started instrument=%s", self._config.instrument)

    def stop(self, timeout_seconds: float = 5.0) -> None:
        self._stop_event.set()
        thread = self._thread
        if thread is not None:
            thread.join(timeout=timeout_seconds)
        logger.info("PulseX live runner stopped instrument=%s", self._config.instrument)

    @property
    def is_running(self) -> bool:
        t = self._thread
        return bool(t and t.is_alive() and not self._stop_event.is_set())

    def get_health(self) -> dict[str, Any]:
        now = datetime.now(tz=timezone.utc)
        age_seconds: float | None = None
        stale = False
        if self._last_tick_at is not None:
            age_seconds = (now - self._last_tick_at.astimezone(timezone.utc)).total_seconds()
            stale = age_seconds >= self._config.stale_tick_threshold_seconds
        if self._source.__class__.__name__ == "KiteTickSource":
            source_name = "kite_polling"
        elif self._source.__class__.__name__ == "MockTickSource":
            source_name = "mock"
        else:
            source_name = "unknown"
        return {
            "running": self.is_running,
            "source": source_name,
            "last_tick_time": self._last_tick_at.isoformat() if self._last_tick_at else None,
            "last_candle_time": self._last_candle_at.isoformat() if self._last_candle_at else None,
            "live_tick_age_seconds": age_seconds,
            "stale_data": stale,
            "stale_threshold_seconds": self._config.stale_tick_threshold_seconds,
            "live_ticks_seen": self._ticks_seen,
            "live_sealed_candles_seen": self._sealed_candles_seen,
            "live_last_error": self._last_error,
            "live_loop_heartbeat_time": self._last_heartbeat_at.isoformat() if self._last_heartbeat_at else None,
        }

    def _run_loop(self) -> None:
        consecutive_errors = 0
        last_heartbeat_monotonic = time.monotonic()
        while not self._stop_event.is_set():
            try:
                tick = self._source.get_next_tick()
                now = datetime.now(tz=timezone.utc)
                self._last_heartbeat_at = now
                if tick is not None:
                    self._last_tick_at = tick.timestamp
                    self._ticks_seen += 1
                    sealed = self._aggregator.add_tick(tick)
                    for candle in sealed:
                        self._sealed_candles_seen += 1
                        self._process_candle(candle)
                consecutive_errors = 0
                if (time.monotonic() - last_heartbeat_monotonic) >= self._config.heartbeat_log_seconds:
                    health = self.get_health()
                    logger.info(
                        "PulseX live heartbeat instrument=%s ticks=%s sealed=%s stale=%s age=%.2f",
                        self._config.instrument,
                        health["live_ticks_seen"],
                        health["live_sealed_candles_seen"],
                        health["stale_data"],
                        health["live_tick_age_seconds"] if health["live_tick_age_seconds"] is not None else -1.0,
                    )
                    last_heartbeat_monotonic = time.monotonic()
                time.sleep(self._config.poll_interval_seconds)
            except Exception as exc:  # noqa: BLE001
                self._last_error = str(exc)
                consecutive_errors += 1
                backoff = min(self._config.max_error_backoff_seconds, 0.25 * (2**min(consecutive_errors, 5)))
                logger.warning("PulseX live loop transient error: %s (retry in %.2fs)", exc, backoff)
                time.sleep(backoff)

    def _process_candle(self, candle: Candle) -> None:
        self._history.append(candle)
        self._last_candle_at = candle.timestamp
        health = self.get_health()
        diagnostics_overrides = {
            "live_loop_heartbeat_time": health["live_loop_heartbeat_time"],
            "live_tick_age_seconds": health["live_tick_age_seconds"],
            "stale_data": health["stale_data"],
            "live_ticks_seen": health["live_ticks_seen"],
            "live_sealed_candles_seen": health["live_sealed_candles_seen"],
            "live_last_error": health["live_last_error"],
        }
        self._pipeline.run_step(
            regime_engine=self._engine,
            candles=self._history,
            close=candle.close,
            output_path=self._config.output_path,
            snapshot_metadata={"source": "pulsex_live"},
            diagnostics_overrides=diagnostics_overrides,
        )
