"""Tick-to-candle aggregation helpers for PulseX live/replay parity."""

from __future__ import annotations

from backend.app.pulsex.data.candle_builder import OneMinuteCandleBuilder
from backend.app.pulsex.data.candle_model import Candle
from backend.app.pulsex.data.tick_model import Tick


class TickToCandleAggregator:
    """Small adapter that turns ticks into sealed 1m candles."""

    def __init__(self, instrument: str) -> None:
        self._builder = OneMinuteCandleBuilder(instrument=instrument)

    def add_tick(self, tick: Tick) -> list[Candle]:
        """Add one tick; return any newly sealed candles."""
        return self._builder.add_tick(tick)

    def flush(self) -> list[Candle]:
        """Flush in-progress candle (typically only on explicit shutdown)."""
        return self._builder.flush()
