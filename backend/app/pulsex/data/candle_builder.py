"""One-minute candle builder for PulseX Phase 1."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from .candle_model import Candle
from .tick_model import Tick


def _minute_bucket(timestamp: datetime) -> datetime:
    """Return the timestamp floored to its exact minute."""
    return timestamp.replace(second=0, microsecond=0)


@dataclass
class _PartialCandle:
    """Mutable candle state while the minute is still forming."""

    minute: datetime
    instrument: str
    open: float
    high: float
    low: float
    close: float
    volume: int
    source: str

    def update(self, tick: Tick) -> None:
        """Update partial OHLCV state with a new tick."""
        self.high = max(self.high, tick.price)
        self.low = min(self.low, tick.price)
        self.close = tick.price
        self.volume += tick.volume

    def finalize(self) -> Candle:
        """Convert partial state into an immutable Candle."""
        return Candle(
            timestamp=self.minute,
            instrument=self.instrument,
            open=self.open,
            high=self.high,
            low=self.low,
            close=self.close,
            volume=self.volume,
            source=self.source,
        )


class OneMinuteCandleBuilder:
    """Builds completed 1-minute candles from sequential ticks."""

    def __init__(self, instrument: str) -> None:
        """Initialize builder for one instrument stream."""
        self._instrument = instrument
        self._current: _PartialCandle | None = None

    def add_tick(self, tick: Tick) -> list[Candle]:
        """
        Add one tick and emit finalized candles.

        A candle is emitted only when a newer minute is observed.
        """
        if tick.instrument != self._instrument:
            raise ValueError("tick instrument does not match builder instrument")

        bucket = _minute_bucket(tick.timestamp)
        emitted: list[Candle] = []

        if self._current is None:
            self._current = _PartialCandle(
                minute=bucket,
                instrument=tick.instrument,
                open=tick.price,
                high=tick.price,
                low=tick.price,
                close=tick.price,
                volume=tick.volume,
                source=tick.source,
            )
            return emitted

        if bucket < self._current.minute:
            raise ValueError("out-of-order tick detected")

        if bucket == self._current.minute:
            self._current.update(tick)
            return emitted

        emitted.append(self._current.finalize())
        self._current = _PartialCandle(
            minute=bucket,
            instrument=tick.instrument,
            open=tick.price,
            high=tick.price,
            low=tick.price,
            close=tick.price,
            volume=tick.volume,
            source=tick.source,
        )
        return emitted

    def flush(self) -> list[Candle]:
        """
        Emit and clear the current in-progress candle.

        Intended for replay/end-of-stream to persist final completed minute.
        """
        if self._current is None:
            return []
        finalized = self._current.finalize()
        self._current = None
        return [finalized]
