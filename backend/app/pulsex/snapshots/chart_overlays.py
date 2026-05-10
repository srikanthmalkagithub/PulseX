"""Pure indicator overlay series for chart payloads (M5)."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any, Literal

from backend.app.pulsex.data.candle_model import Candle
from backend.app.pulsex.indicators.ema import ema
from backend.app.pulsex.indicators.vwap import running_session_vwap

SeriesId = Literal["vwap", "ema_20", "ema_50"]


def _line_overlay(
    *,
    series_id: SeriesId,
    label: str,
    timeframe: str,
    candles: Sequence[Candle],
    values: list[float],
) -> dict[str, Any]:
    if len(values) != len(candles):
        raise ValueError("values length must match candles")
    return {
        "kind": "line",
        "series_id": series_id,
        "label": label,
        "timeframe": timeframe,
        "data": [{"time": c.timestamp.isoformat(), "value": float(v)} for c, v in zip(candles, values, strict=True)],
        "confidence": 100,
        "evidence": [],
    }


def build_indicator_overlays(candles: Sequence[Candle], timeframe: str) -> list[dict[str, Any]]:
    """
    VWAP (session cumulative from candle list), EMA20, EMA50 on closes.

    Uses the same helpers as regime scoring. EMA is seeded with the first close
    and fills all bars (no NaN gaps); early bars are warm-up by classic TA standards
    but values are deterministic for replay.
    """
    if not candles:
        return []
    candle_list = list(candles)
    closes = [c.close for c in candle_list]
    vwap_values = running_session_vwap(candle_list)
    ema20_values = ema(closes, period=20)
    ema50_values = ema(closes, period=50)
    return [
        _line_overlay(
            series_id="vwap",
            label="Session VWAP",
            timeframe=timeframe,
            candles=candle_list,
            values=vwap_values,
        ),
        _line_overlay(
            series_id="ema_20",
            label="EMA 20",
            timeframe=timeframe,
            candles=candle_list,
            values=ema20_values,
        ),
        _line_overlay(
            series_id="ema_50",
            label="EMA 50",
            timeframe=timeframe,
            candles=candle_list,
            values=ema50_values,
        ),
    ]
