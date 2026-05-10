"""M5 indicator overlay builder tests (pure, no I/O)."""

from __future__ import annotations

from datetime import datetime

from backend.app.pulsex.data.candle_model import Candle
from backend.app.pulsex.indicators.ema import ema
from backend.app.pulsex.indicators.vwap import running_session_vwap
from backend.app.pulsex.snapshots.chart_overlays import build_indicator_overlays


def _c(ts: str, *, o: float, h: float, l: float, c: float, v: int = 100) -> Candle:
    return Candle(
        timestamp=datetime.fromisoformat(ts),
        instrument="NIFTY",
        open=o,
        high=h,
        low=l,
        close=c,
        volume=v,
        source="replay",
    )


def test_build_indicator_overlays_empty() -> None:
    assert build_indicator_overlays([], "1m") == []


def test_build_indicator_overlays_shape_and_series_ids() -> None:
    candles = [
        _c("2026-04-24T09:15:00+05:30", o=100.0, h=101.0, l=99.0, c=100.5),
        _c("2026-04-24T09:16:00+05:30", o=100.5, h=102.0, l=100.0, c=101.2),
    ]
    overlays = build_indicator_overlays(candles, "1m")
    assert len(overlays) == 3
    ids = [o["series_id"] for o in overlays]
    assert ids == ["vwap", "ema_20", "ema_50"]
    for o in overlays:
        assert o["kind"] == "line"
        assert o["timeframe"] == "1m"
        assert o["confidence"] == 100
        assert o["evidence"] == []
        assert len(o["data"]) == 2
        assert set(o["data"][0]) == {"time", "value"}


def test_build_indicator_overlays_values_match_helpers() -> None:
    candles = [
        _c("2026-04-24T09:15:00+05:30", o=100.0, h=101.0, l=99.0, c=100.0, v=100),
        _c("2026-04-24T09:16:00+05:30", o=100.0, h=102.0, l=99.5, c=101.0, v=200),
    ]
    overlays = build_indicator_overlays(candles, "5m")
    vw = running_session_vwap(candles)
    e20 = ema([c.close for c in candles], 20)
    e50 = ema([c.close for c in candles], 50)
    assert [p["value"] for p in overlays[0]["data"]] == vw
    assert [p["value"] for p in overlays[1]["data"]] == e20
    assert [p["value"] for p in overlays[2]["data"]] == e50


def test_build_indicator_overlays_single_candle_warmup() -> None:
    candles = [_c("2026-04-24T09:15:00+05:30", o=50.0, h=51.0, l=49.0, c=50.5, v=0)]
    overlays = build_indicator_overlays(candles, "1m")
    assert len(overlays) == 3
    for o in overlays:
        assert len(o["data"]) == 1
        assert o["data"][0]["value"] == 50.5
