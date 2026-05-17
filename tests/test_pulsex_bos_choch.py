"""M11 — BOS / CHoCH from confirmed swing observations only."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from backend.app.pulsex.data.candle_model import Candle
from backend.app.pulsex.intelligence.structure.bos_choch import (
    StructureBreakConfig,
    detect_structure_transitions,
)
from backend.app.pulsex.intelligence.structure.swing_structure import (
    STRUCTURE_BLOCK_SCHEMA,
    build_chart_structure_block,
)

IST = timezone(timedelta(hours=5, minutes=30))


def _c(i: int, o: float, h: float, l: float, cl: float) -> Candle:
    base = datetime(2026, 4, 24, 9, 15, tzinfo=IST) + timedelta(minutes=i)
    return Candle(
        timestamp=base,
        instrument="NIFTY",
        open=o,
        high=h,
        low=l,
        close=cl,
        volume=1,
        source="replay",
    )


def _manual_observations_bull_trend_break() -> list[dict]:
    """HH + HL visible; last swing high 110 @ index 10 — break with close > 110."""
    return [
        {"candle_index": 3, "time": "", "kind": "swing_low", "price": 99.0, "label": None},
        {"candle_index": 5, "time": "", "kind": "swing_high", "price": 105.0, "label": None},
        {"candle_index": 7, "time": "", "kind": "swing_low", "price": 102.0, "label": "HL"},
        {"candle_index": 10, "time": "", "kind": "swing_high", "price": 110.0, "label": "HH"},
    ]


def _candles_for_manual(swing_high_idx: int = 12) -> list[Candle]:
    """Gradual rise; all closes stay above 102 after the HL @ 102 (index 7) confirms."""
    out: list[Candle] = []
    for i in range(swing_high_idx + 1):
        base = 100.0 + i * 0.85
        o, h, l, cl = base, base + 1.2, base - 0.4, base + 0.35
        if i < 7:
            l = base - 0.9
        if i >= 7:
            l = max(l, 102.5)
            cl = max(cl, 103.0)
        if i == 12:
            cl = 111.0
            h = 111.5
        out.append(_c(i, o, h, l, cl))
    return out


def test_bullish_bos_close_above_last_swing_high() -> None:
    candles = _candles_for_manual()
    obs = _manual_observations_bull_trend_break()
    tr = detect_structure_transitions(candles, obs, swing_right=2)
    bullish_bos = [t for t in tr if t["type"] == "BOS" and t["direction"] == "bullish"]
    assert len(bullish_bos) >= 1
    assert bullish_bos[0]["broken_level"] == 110.0
    assert "close_above_last_swing_high" in bullish_bos[0]["evidence"]


def test_bearish_bos_close_below_last_swing_low() -> None:
    obs = [
        {"candle_index": 3, "time": "", "kind": "swing_high", "price": 108.0, "label": None},
        {"candle_index": 5, "time": "", "kind": "swing_low", "price": 100.0, "label": None},
        {"candle_index": 8, "time": "", "kind": "swing_high", "price": 105.0, "label": "LH"},
        {"candle_index": 10, "time": "", "kind": "swing_low", "price": 95.0, "label": "LL"},
    ]
    candles = []
    for i in range(13):
        o, h, l, cl = 102.0 - i * 0.05, 102.5 - i * 0.05, 101.5 - i * 0.05, 102.1 - i * 0.05
        if i == 12:
            cl = 94.0
            l = 93.5
        candles.append(_c(i, o, h, l, cl))
    tr = detect_structure_transitions(candles, obs, swing_right=2)
    bear_bos = [t for t in tr if t["type"] == "BOS" and t["direction"] == "bearish"]
    assert len(bear_bos) >= 1
    assert bear_bos[0]["broken_level"] == 95.0


def test_bullish_choch_from_bear_structure() -> None:
    obs = [
        {"candle_index": 5, "time": "", "kind": "swing_low", "price": 98.0, "label": None},
        {"candle_index": 8, "time": "", "kind": "swing_high", "price": 108.0, "label": "LH"},
        {"candle_index": 10, "time": "", "kind": "swing_low", "price": 95.0, "label": "LL"},
    ]
    candles = []
    for i in range(13):
        o, h, l, cl = 100.0, 101.0, 99.0, 100.0
        if i == 12:
            cl = 109.0
            h = 109.5
        candles.append(_c(i, o, h, l, cl))
    tr = detect_structure_transitions(candles, obs, swing_right=2)
    choch = [t for t in tr if t["type"] == "CHOCH" and t["direction"] == "bullish"]
    assert len(choch) >= 1
    assert choch[0]["broken_level"] == 108.0


def test_bearish_choch_from_bull_structure() -> None:
    obs = [
        {"candle_index": 5, "time": "", "kind": "swing_high", "price": 112.0, "label": None},
        {"candle_index": 8, "time": "", "kind": "swing_low", "price": 100.0, "label": "HL"},
        {"candle_index": 10, "time": "", "kind": "swing_high", "price": 115.0, "label": "HH"},
    ]
    candles = []
    for i in range(13):
        o, h, l, cl = 108.0, 109.0, 107.0, 108.0
        if i == 12:
            cl = 99.0
            l = 98.5
        candles.append(_c(i, o, h, l, cl))
    tr = detect_structure_transitions(candles, obs, swing_right=2)
    choch = [t for t in tr if t["type"] == "CHOCH" and t["direction"] == "bearish"]
    assert len(choch) >= 1
    assert choch[0]["broken_level"] == 100.0


def test_no_duplicate_bull_transition_same_swing_source() -> None:
    obs = _manual_observations_bull_trend_break()
    candles = _candles_for_manual()
    candles.append(_c(13, 110.0, 112.0, 109.0, 111.5))
    tr = detect_structure_transitions(candles, obs, swing_right=2)
    bull_110 = [t for t in tr if t["direction"] == "bullish" and t["broken_level"] == 110.0]
    assert len(bull_110) == 1


def test_min_close_beyond_threshold_suppresses_marginal_break() -> None:
    obs = _manual_observations_bull_trend_break()
    candles = _candles_for_manual()
    # level 110, close 110.0 — not strictly greater; no bullish break vs 110
    last = candles[-1]
    candles[-1] = Candle(
        timestamp=last.timestamp,
        instrument=last.instrument,
        open=109.0,
        high=110.5,
        low=108.0,
        close=110.0,
        volume=1,
        source="replay",
    )
    tr = detect_structure_transitions(candles, obs, swing_right=2, config=StructureBreakConfig(min_close_beyond=0.0))
    assert not any(t["direction"] == "bullish" and t["broken_level"] == 110.0 for t in tr)


def test_no_future_leakage_swing_not_visible_until_confirmed() -> None:
    """Pivot at index 50 must not influence transitions before bar 52 (right=2)."""
    obs = [
        {"candle_index": 5, "time": "", "kind": "swing_high", "price": 200.0, "label": "HH"},
        {"candle_index": 50, "time": "", "kind": "swing_high", "price": 50.0, "label": "LH"},
    ]
    candles = [_c(i, 100.0, 101.0, 99.0, 100.0) for i in range(20)]
    tr = detect_structure_transitions(candles, obs, swing_right=2)
    for t in tr:
        # event time must be >= confirmation of any used swing; 200 level would need close > 200
        assert t["broken_level"] != 50.0


def test_determinism_repeated_call() -> None:
    candles = _candles_for_manual()
    obs = _manual_observations_bull_trend_break()
    a = detect_structure_transitions(candles, obs, swing_right=2)
    b = detect_structure_transitions(candles, obs, swing_right=2)
    assert a == b


def test_build_chart_structure_block_includes_transitions() -> None:
    candles = [
        _c(0, 100, 101, 99, 100),
        _c(1, 100, 102, 99, 101),
        _c(2, 101, 103, 100, 102),
        _c(3, 102, 104, 101, 103),
        _c(4, 103, 110, 102, 109),
        _c(5, 109, 110, 105, 106),
        _c(6, 106, 107, 104, 105),
        _c(7, 105, 106, 100, 101),
        _c(8, 101, 102, 98, 99),
        _c(9, 99, 100, 95, 96),
        _c(10, 96, 97, 92, 93),
        _c(11, 93, 94, 90, 91),
        _c(12, 91, 92, 88, 89),
    ]
    block = build_chart_structure_block(candles, left=2, right=2)
    assert block["schema"] == STRUCTURE_BLOCK_SCHEMA
    assert "transitions" in block
    assert isinstance(block["transitions"], list)
    assert "zones" in block
    assert isinstance(block["zones"], list)
    for t in block["transitions"]:
        assert set(t.keys()) == {
            "time",
            "type",
            "direction",
            "broken_level",
            "source_swing_time",
            "confidence",
            "confidence_tier",
            "evidence",
        }
