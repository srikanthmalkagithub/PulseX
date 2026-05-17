"""M9 — swing pivots and HH/HL/LH/LL labels (pure structure intelligence)."""

from __future__ import annotations

from datetime import datetime

import pytest

from backend.app.pulsex.data.candle_model import Candle
from backend.app.pulsex.intelligence.structure.swing_structure import (
    STRUCTURE_BLOCK_SCHEMA,
    ConfirmedSwing,
    build_chart_structure_block,
    detect_confirmed_swings,
    label_swing_sequence,
)


def _c(ts: str, o: float, h: float, l: float, cl: float) -> Candle:
    return Candle(
        timestamp=datetime.fromisoformat(ts),
        instrument="NIFTY",
        open=o,
        high=h,
        low=l,
        close=cl,
        volume=1,
        source="replay",
    )


def test_detect_no_swings_insufficient_bars() -> None:
    candles = [
        _c("2026-04-24T09:15:00+05:30", 100, 101, 99, 100),
        _c("2026-04-24T09:16:00+05:30", 100, 102, 99, 101),
    ]
    assert detect_confirmed_swings(candles, left=2, right=2) == []


def test_detect_swing_high_center_strictly_highest() -> None:
    # index 4 is peak; need n >= 7 for i=4 confirmed with right=2 → last index 4 when n=7
    candles = [
        _c("2026-04-24T09:15:00+05:30", 90, 91, 89, 90),
        _c("2026-04-24T09:16:00+05:30", 90, 92, 89, 91),
        _c("2026-04-24T09:17:00+05:30", 91, 94, 90, 92),
        _c("2026-04-24T09:18:00+05:30", 92, 96, 91, 93),
        _c("2026-04-24T09:19:00+05:30", 93, 100, 92, 99),  # peak high 100
        _c("2026-04-24T09:20:00+05:30", 97, 98, 95, 96),
        _c("2026-04-24T09:21:00+05:30", 96, 97, 93, 94),
    ]
    swings = detect_confirmed_swings(candles, left=2, right=2)
    highs = [s for s in swings if s.kind == "swing_high"]
    assert len(highs) == 1
    assert highs[0].candle_index == 4
    assert highs[0].price == 100.0


def test_detect_swing_low_center_strictly_lowest() -> None:
    candles = [
        _c("2026-04-24T09:15:00+05:30", 100, 101, 99, 100),
        _c("2026-04-24T09:16:00+05:30", 100, 101, 98, 99),
        _c("2026-04-24T09:17:00+05:30", 99, 100, 97, 98),
        _c("2026-04-24T09:18:00+05:30", 98, 99, 96, 97),
        _c("2026-04-24T09:19:00+05:30", 97, 98, 90, 95),  # trough low 90
        _c("2026-04-24T09:20:00+05:30", 95, 97, 92, 96),
        _c("2026-04-24T09:21:00+05:30", 96, 99, 93, 98),
    ]
    swings = detect_confirmed_swings(candles, left=2, right=2)
    lows = [s for s in swings if s.kind == "swing_low"]
    assert len(lows) == 1
    assert lows[0].candle_index == 4
    assert lows[0].price == 90.0


def test_detect_no_lookahead_last_bar_not_confirmed_as_center() -> None:
    """Latest candle cannot be a swing center with right=2 (needs two future bars)."""
    candles = [
        _c("2026-04-24T09:15:00+05:30", 100, 101, 99, 100),
        _c("2026-04-24T09:16:00+05:30", 100, 102, 99, 101),
        _c("2026-04-24T09:17:00+05:30", 101, 110, 100, 109),  # spike high — latest bar
    ]
    swings = detect_confirmed_swings(candles, left=1, right=1)
    assert swings == []


def test_label_highs_hh_then_lh() -> None:
    swings = [
        ConfirmedSwing(0, "t0", "swing_high", 100.0),
        ConfirmedSwing(2, "t2", "swing_high", 110.0),
        ConfirmedSwing(4, "t4", "swing_high", 105.0),
    ]
    rows = label_swing_sequence(swings)
    highs = [r for r in rows if r["kind"] == "swing_high"]
    assert highs[0]["label"] is None
    assert highs[1]["label"] == "HH"
    assert highs[2]["label"] == "LH"


def test_label_lows_hl_then_ll() -> None:
    swings = [
        ConfirmedSwing(1, "t1", "swing_low", 100.0),
        ConfirmedSwing(3, "t3", "swing_low", 105.0),
        ConfirmedSwing(5, "t5", "swing_low", 102.0),
    ]
    rows = label_swing_sequence(swings)
    lows = [r for r in rows if r["kind"] == "swing_low"]
    assert lows[0]["label"] is None
    assert lows[1]["label"] == "HL"
    assert lows[2]["label"] == "LL"


def test_label_equal_price_no_hh_hl() -> None:
    swings = [
        ConfirmedSwing(0, "t0", "swing_high", 100.0),
        ConfirmedSwing(2, "t2", "swing_high", 100.0),
    ]
    rows = label_swing_sequence(swings)
    assert rows[1]["label"] is None


def test_build_chart_structure_block_shape() -> None:
    candles = [
        _c("2026-04-24T09:15:00+05:30", 90, 91, 89, 90),
        _c("2026-04-24T09:16:00+05:30", 90, 92, 89, 91),
        _c("2026-04-24T09:17:00+05:30", 91, 94, 90, 92),
        _c("2026-04-24T09:18:00+05:30", 92, 96, 91, 93),
        _c("2026-04-24T09:19:00+05:30", 93, 100, 92, 99),
        _c("2026-04-24T09:20:00+05:30", 97, 98, 95, 96),
        _c("2026-04-24T09:21:00+05:30", 96, 97, 93, 94),
    ]
    block = build_chart_structure_block(candles, left=2, right=2)
    assert block["schema"] == STRUCTURE_BLOCK_SCHEMA
    assert block["swing_left"] == 2
    assert block["swing_right"] == 2
    assert block["tuning_diagnostics"]["instrument"] == "NIFTY"
    assert block["tuning_diagnostics"]["swing_spacing_bars"] == 4
    assert "transitions" in block
    assert isinstance(block["transitions"], list)
    assert len(block["observations"]) >= 1
    obs = block["observations"][0]
    assert set(obs.keys()) == {"candle_index", "time", "kind", "price", "label", "confidence_tier"}
    assert "liquidity_events" in block
    assert isinstance(block["liquidity_events"], list)


def test_build_chart_structure_block_applies_sensex_defaults() -> None:
    candles = [
        Candle(
            timestamp=datetime.fromisoformat("2026-04-24T09:15:00+05:30"),
            instrument="SENSEX",
            open=90,
            high=91,
            low=89,
            close=90,
            volume=1,
            source="replay",
        )
    ]
    block = build_chart_structure_block(candles, instrument="SENSEX")
    assert block["tuning_diagnostics"]["instrument"] == "SENSEX"
    assert block["tuning_diagnostics"]["swing_spacing_bars"] == 5
    assert block["tuning_diagnostics"]["prominence_atr_multiplier"] == 0.22


def test_invalid_window_raises() -> None:
    with pytest.raises(ValueError):
        detect_confirmed_swings([], left=-1, right=2)
