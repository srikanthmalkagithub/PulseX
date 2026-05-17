"""M7 chart marker builder tests."""

from __future__ import annotations

from datetime import datetime, timezone

from backend.app.pulsex.data.candle_model import Candle
from backend.app.pulsex.decision.decision_model import DecisionResult
from backend.app.pulsex.decision.decision_types import DecisionType
from backend.app.pulsex.snapshots.chart_markers import build_decision_chart_markers


def _c(ts: str, close: float) -> Candle:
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


def test_build_markers_empty_candles() -> None:
    dr = DecisionResult(
        timestamp=datetime.now(timezone.utc),
        instrument="NIFTY",
        decision=DecisionType.BUY,
        direction="BULLISH",
        confidence=70,
        reason="x",
        diagnostics={},
    )
    assert build_decision_chart_markers([], dr) == []


def test_build_markers_no_decision() -> None:
    candles = [_c("2026-04-24T09:15:00+05:30", 100.0)]
    assert build_decision_chart_markers(candles, None) == []


def test_build_markers_no_trade() -> None:
    candles = [_c("2026-04-24T09:15:00+05:30", 100.0)]
    dr = DecisionResult(
        timestamp=candles[0].timestamp,
        instrument="NIFTY",
        decision=DecisionType.NO_TRADE,
        direction="NEUTRAL",
        confidence=0,
        reason="none",
        diagnostics={},
    )
    assert build_decision_chart_markers(candles, dr) == []


def test_build_markers_buy_aligns_latest_candle_time() -> None:
    candles = [
        _c("2026-04-24T09:15:00+05:30", 100.0),
        _c("2026-04-24T09:16:00+05:30", 101.0),
    ]
    dr = DecisionResult(
        timestamp=candles[-1].timestamp,
        instrument="NIFTY",
        decision=DecisionType.BUY,
        direction="BULLISH",
        confidence=85,
        reason="confirmed",
        diagnostics={"stage": "confirm_logic"},
    )
    markers = build_decision_chart_markers(candles, dr)
    assert len(markers) == 1
    m = markers[0]
    assert m["time"] == candles[-1].timestamp.isoformat()
    assert m["position"] == "belowBar"
    assert m["shape"] == "arrowUp"
    assert m["decision_type"] == "BUY"
    assert m["confidence"] == 85
    assert m["confidence_tier"] == "HIGH"
    assert m["reason"] == "confirmed"
    assert m["evidence"] == []
    assert m["label"] == "BUY"


def test_build_markers_sell_watch_positions() -> None:
    c = [_c("2026-04-24T09:15:00+05:30", 100.0)]
    sell = DecisionResult(
        timestamp=c[0].timestamp,
        instrument="NIFTY",
        decision=DecisionType.SELL,
        direction="BEARISH",
        confidence=80,
        reason="s",
        diagnostics={},
    )
    assert build_decision_chart_markers(c, sell)[0]["position"] == "aboveBar"
    assert build_decision_chart_markers(c, sell)[0]["shape"] == "arrowDown"

    wb = DecisionResult(
        timestamp=c[0].timestamp,
        instrument="NIFTY",
        decision=DecisionType.WATCH_BUY,
        direction="BULLISH",
        confidence=55,
        reason="w",
        diagnostics={},
    )
    assert build_decision_chart_markers(c, wb)[0]["position"] == "belowBar"
    assert build_decision_chart_markers(c, wb)[0]["shape"] == "circle"

    ws = DecisionResult(
        timestamp=c[0].timestamp,
        instrument="NIFTY",
        decision=DecisionType.WATCH_SELL,
        direction="BEARISH",
        confidence=55,
        reason="w",
        diagnostics={},
    )
    assert build_decision_chart_markers(c, ws)[0]["position"] == "aboveBar"
    assert build_decision_chart_markers(c, ws)[0]["shape"] == "circle"
