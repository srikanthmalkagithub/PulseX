"""CSV replay data loading for PulseX Phase 1."""

from __future__ import annotations

import csv
from datetime import datetime
from pathlib import Path

from backend.app.pulsex.data.candle_model import Candle

REQUIRED_COLUMNS = {"timestamp", "instrument", "open", "high", "low", "close", "volume"}


def _parse_timestamp(value: str) -> datetime:
    timestamp = datetime.fromisoformat(value)
    if timestamp.tzinfo is None or timestamp.utcoffset() is None:
        raise ValueError("timestamp must be timezone-aware")
    return timestamp


def load_replay_candles(csv_path: str | Path) -> list[Candle]:
    """Load, validate, sort, and deduplicate replay candles from CSV."""
    source_path = Path(csv_path)
    if not source_path.exists():
        raise FileNotFoundError(f"replay csv not found: {source_path}")

    with source_path.open("r", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        if reader.fieldnames is None:
            raise ValueError("csv is missing a header row")
        missing = REQUIRED_COLUMNS.difference(reader.fieldnames)
        if missing:
            raise ValueError(f"csv missing required columns: {sorted(missing)}")

        candles: list[Candle] = []
        for row in reader:
            candles.append(
                Candle(
                    timestamp=_parse_timestamp(row["timestamp"]),
                    instrument=row["instrument"].strip(),
                    open=float(row["open"]),
                    high=float(row["high"]),
                    low=float(row["low"]),
                    close=float(row["close"]),
                    volume=int(row["volume"]),
                    source="replay",
                )
            )

    candles.sort(key=lambda candle: (candle.timestamp, candle.instrument))
    seen: set[tuple[datetime, str]] = set()
    for candle in candles:
        key = (candle.timestamp, candle.instrument)
        if key in seen:
            raise ValueError("duplicate candle detected for timestamp/instrument")
        seen.add(key)
    return candles
