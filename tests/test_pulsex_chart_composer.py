"""Pure chart composer tests (M4, no I/O)."""

from __future__ import annotations

from datetime import datetime, timezone

from backend.app.pulsex.data.candle_model import Candle
from backend.app.pulsex.decision.decision_model import DecisionResult
from backend.app.pulsex.decision.decision_types import DecisionType
from backend.app.pulsex.snapshots.chart_composer import CHART_SCHEMA_VERSION, compose_chart_payload


def _candle(ts: str, close: float) -> Candle:
    return Candle(
        timestamp=datetime.fromisoformat(ts),
        instrument="NIFTY",
        open=close - 0.1,
        high=close + 0.2,
        low=close - 0.2,
        close=close,
        volume=100,
        source="replay",
    )


def test_compose_chart_payload_shape_and_candles() -> None:
    candles = [
        _candle("2026-04-24T09:15:00+05:30", 100.0),
        _candle("2026-04-24T09:16:00+05:30", 101.0),
    ]
    gen = datetime(2026, 4, 24, 9, 16, tzinfo=timezone.utc)
    payload = compose_chart_payload(
        candles=candles,
        instrument="NIFTY",
        timeframe="1m",
        generated_at=gen,
        source="test",
        provenance={"unit": True},
    )
    assert payload["schema_version"] == CHART_SCHEMA_VERSION
    assert payload["instrument"] == "NIFTY"
    assert payload["timeframe"] == "1m"
    assert payload["generated_at"] == gen.isoformat()
    assert payload["source"] == "test"
    assert len(payload["overlays"]) == 3
    assert {o["series_id"] for o in payload["overlays"]} == {"vwap", "ema_20", "ema_50"}
    assert payload["markers"] == []
    assert payload["provenance"]["unit"] is True
    assert payload["provenance"]["candle_count"] == 2
    assert len(payload["candles"]) == 2
    row = payload["candles"][0]
    assert row["time"] == candles[0].timestamp.isoformat()
    assert row["open"] == candles[0].open
    assert row["is_sealed"] is True


def test_compose_chart_payload_empty_candles() -> None:
    gen = datetime(2026, 1, 1, tzinfo=timezone.utc)
    payload = compose_chart_payload(
        candles=[],
        instrument="NIFTY",
        timeframe="1m",
        generated_at=gen,
    )
    assert payload["candles"] == []
    assert payload["overlays"] == []
    assert payload["markers"] == []
    assert payload["provenance"]["candle_count"] == 0


def test_compose_chart_payload_explicit_overlays_override() -> None:
    candles = [_candle("2026-04-24T09:15:00+05:30", 100.0)]
    gen = datetime(2026, 4, 24, 9, 15, tzinfo=timezone.utc)
    custom = [{"kind": "line", "series_id": "vwap", "label": "x", "timeframe": "1m", "data": [], "confidence": 100, "evidence": []}]
    payload = compose_chart_payload(
        candles=candles,
        instrument="NIFTY",
        timeframe="1m",
        generated_at=gen,
        overlays=custom,
    )
    assert payload["overlays"] == custom


def test_compose_chart_payload_includes_marker_when_buy() -> None:
    candles = [
        _candle("2026-04-24T09:15:00+05:30", 100.0),
        _candle("2026-04-24T09:16:00+05:30", 101.0),
    ]
    gen = datetime(2026, 4, 24, 9, 16, tzinfo=timezone.utc)
    dr = DecisionResult(
        timestamp=candles[-1].timestamp,
        instrument="NIFTY",
        decision=DecisionType.BUY,
        direction="BULLISH",
        confidence=88,
        reason="buy reason",
        diagnostics={},
    )
    payload = compose_chart_payload(
        candles=candles,
        instrument="NIFTY",
        timeframe="1m",
        generated_at=gen,
        decision_result=dr,
    )
    assert len(payload["markers"]) == 1
    assert payload["markers"][0]["decision_type"] == "BUY"
    assert payload["markers"][0]["time"] == candles[-1].timestamp.isoformat()


def test_compose_chart_payload_markers_override_skips_builder() -> None:
    candles = [_candle("2026-04-24T09:15:00+05:30", 100.0)]
    gen = datetime(2026, 4, 24, 9, 15, tzinfo=timezone.utc)
    custom_markers = [
        {
            "time": candles[0].timestamp.isoformat(),
            "position": "belowBar",
            "shape": "arrowUp",
            "label": "X",
            "decision_type": "BUY",
            "confidence": 1,
            "reason": "",
            "evidence": [],
        }
    ]
    dr = DecisionResult(
        timestamp=candles[0].timestamp,
        instrument="NIFTY",
        decision=DecisionType.SELL,
        direction="BEARISH",
        confidence=99,
        reason="ignored when markers overridden",
        diagnostics={},
    )
    payload = compose_chart_payload(
        candles=candles,
        instrument="NIFTY",
        timeframe="1m",
        generated_at=gen,
        decision_result=dr,
        markers=custom_markers,
    )
    assert payload["markers"] == custom_markers
