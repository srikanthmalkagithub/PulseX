"""M15 — liquidity sweep observations (backend-only)."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest

from backend.app.pulsex.data.candle_model import Candle
from backend.app.pulsex.intelligence.structure.liquidity_sweeps import (
    LiquiditySweepConfig,
    build_liquidity_events,
)
from backend.app.pulsex.intelligence.structure.swing_structure import build_chart_structure_block
from backend.app.pulsex.intelligence.structure.zones import build_structure_zones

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


def _candles_bullish_sweep_fixture() -> list[Candle]:
    """Confirmed swing low at index 4 (low 90); first eligible sweep bar index 7."""
    return [
        _c(0, 100, 101, 99, 100),
        _c(1, 100, 101, 98, 99),
        _c(2, 99, 100, 97, 98),
        _c(3, 98, 99, 96, 97),
        _c(4, 97, 98, 90, 95),
        _c(5, 95, 97, 92, 96),
        _c(6, 96, 99, 93, 98),
        _c(7, 98, 99, 88, 91),
    ]


def _candles_bearish_sweep_fixture() -> list[Candle]:
    """Confirmed swing high at index 4 (high 100); first eligible sweep bar index 7."""
    return [
        _c(0, 90, 91, 89, 90),
        _c(1, 90, 92, 89, 91),
        _c(2, 91, 94, 90, 92),
        _c(3, 92, 96, 91, 93),
        _c(4, 93, 100, 92, 99),
        _c(5, 97, 98, 95, 96),
        _c(6, 96, 97, 93, 94),
        _c(7, 94, 102, 93, 98),
    ]


def test_bullish_liquidity_sweep_below_swing_low_with_reclaim() -> None:
    candles = _candles_bullish_sweep_fixture()
    block = build_chart_structure_block(candles, left=2, right=2)
    sweeps = block["liquidity_events"]
    bullish = [e for e in sweeps if e["direction"] == "bullish"]
    assert len(bullish) >= 1
    assert bullish[0]["type"] == "liquidity_sweep"
    assert bullish[0]["swept_level"] == 90.0
    assert bullish[0]["time"] == candles[7].timestamp.isoformat()
    assert set(bullish[0].keys()) >= {
        "time",
        "type",
        "direction",
        "swept_level",
        "source",
        "source_time",
        "confidence",
        "confidence_tier",
        "evidence",
    }


def test_bearish_liquidity_sweep_above_swing_high_with_reclaim() -> None:
    candles = _candles_bearish_sweep_fixture()
    block = build_chart_structure_block(candles, left=2, right=2)
    bearish = [e for e in block["liquidity_events"] if e["direction"] == "bearish"]
    assert len(bearish) >= 1
    assert bearish[0]["swept_level"] == 100.0
    assert bearish[0]["time"] == candles[7].timestamp.isoformat()


def test_zone_based_sweep_marks_source_zone_when_zones_present() -> None:
    candles = _candles_bullish_sweep_fixture()
    block = build_chart_structure_block(candles, left=2, right=2)
    bullish = [e for e in block["liquidity_events"] if e["direction"] == "bullish"]
    assert bullish[0]["source"] == "zone"


def test_swing_source_when_zones_empty() -> None:
    candles = _candles_bullish_sweep_fixture()
    block = build_chart_structure_block(candles, left=2, right=2)
    obs = block["observations"]
    ev = build_liquidity_events(candles, obs, [], swing_right=2)
    bullish = [e for e in ev if e["direction"] == "bullish"]
    assert bullish[0]["source"] == "swing"


def test_demand_zone_low_matches_swing_only_build_zones() -> None:
    """Explicit zone row: sweep still detected using zone low."""
    candles = _candles_bullish_sweep_fixture()
    block = build_chart_structure_block(candles, left=2, right=2)
    zones = build_structure_zones(candles, block["observations"], swing_right=2)
    ev = build_liquidity_events(candles, block["observations"], zones, swing_right=2)
    assert any(e["direction"] == "bullish" and e["source"] == "zone" for e in ev)


def test_no_sweep_without_reclaim_close() -> None:
    candles = _candles_bullish_sweep_fixture()
    candles[7] = _c(7, 98, 99, 88, 89)
    block = build_chart_structure_block(candles, left=2, right=2)
    assert not any(e["direction"] == "bullish" for e in block["liquidity_events"])


def test_liquidity_sweep_bar_never_before_confirmation_window() -> None:
    """No lookahead: sweep bar index must be >= pivot + swing_right + 1."""
    candles = _candles_bullish_sweep_fixture()
    block = build_chart_structure_block(candles, left=2, right=2)
    swing_right = block["swing_right"]
    for e in block["liquidity_events"]:
        pivot_ci = next(int(x.split("=", 1)[1]) for x in e["evidence"] if x.startswith("pivot_candle_index="))
        bar_idx = next(i for i, c in enumerate(candles) if c.timestamp.isoformat() == e["time"])
        assert bar_idx >= pivot_ci + swing_right + 1


def test_min_penetration_requires_deeper_wick() -> None:
    candles = _candles_bullish_sweep_fixture()
    candles[7] = _c(7, 98, 99, 89.5, 91)
    block = build_chart_structure_block(candles, left=2, right=2, liquidity_config=LiquiditySweepConfig(min_penetration=1.0))
    assert not any(e["direction"] == "bullish" for e in block["liquidity_events"])


def test_build_liquidity_events_is_deterministic() -> None:
    candles = _candles_bullish_sweep_fixture()
    block = build_chart_structure_block(candles, left=2, right=2)
    a = build_liquidity_events(candles, block["observations"], block["zones"], swing_right=2)
    b = build_liquidity_events(candles, block["observations"], block["zones"], swing_right=2)
    assert a == b


def test_negative_min_penetration_rejected() -> None:
    candles = _candles_bullish_sweep_fixture()
    block = build_chart_structure_block(candles, left=2, right=2)
    with pytest.raises(ValueError, match="min_penetration"):
        build_liquidity_events(
            candles,
            block["observations"],
            block["zones"],
            swing_right=2,
            config=LiquiditySweepConfig(min_penetration=-0.01),
        )


def test_liquidity_event_dto_keys() -> None:
    candles = _candles_bullish_sweep_fixture()
    block = build_chart_structure_block(candles, left=2, right=2)
    e = next(x for x in block["liquidity_events"] if x["direction"] == "bullish")
    assert set(e.keys()) == {
        "time",
        "type",
        "direction",
        "swept_level",
        "source",
        "source_time",
        "confidence",
        "confidence_tier",
        "evidence",
    }
