"""M13 — supply/demand zones from confirmed swing observations."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from backend.app.pulsex.data.candle_model import Candle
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


def test_supply_zone_bounds_match_source_candle_wick_range() -> None:
    candles = [_c(j, 98, 102, 97, 99) for j in range(8)]
    obs = [{"candle_index": 3, "time": candles[3].timestamp.isoformat(), "kind": "swing_high", "price": 102.0, "label": "HH"}]
    zones = build_structure_zones(candles, obs, swing_right=2)
    assert len(zones) == 1
    z = zones[0]
    assert z["type"] == "supply"
    assert z["low"] == 97.0
    assert z["high"] == 102.0
    assert z["zone_id"] == "supply-3-swing_high"
    assert z["start_time"] == obs[0]["time"]


def test_demand_zone_bounds_match_source_candle_wick_range() -> None:
    candles = [_c(j, 100, 101, 99, 100) for j in range(8)]
    obs = [{"candle_index": 4, "time": candles[4].timestamp.isoformat(), "kind": "swing_low", "price": 99.0, "label": "HL"}]
    zones = build_structure_zones(candles, obs, swing_right=2)
    assert len(zones) == 1
    z = zones[0]
    assert z["type"] == "demand"
    assert z["low"] == 99.0
    assert z["high"] == 101.0


def test_supply_broken_when_close_above_zone_high_after_confirmation() -> None:
    candles = [_c(0, 98, 100, 97, 99), _c(1, 99, 101, 98, 100), _c(2, 100, 105, 99, 104)]
    for j in range(3, 10):
        candles.append(_c(j, 103, 104, 102, 103))
    candles[6] = _c(6, 103, 107, 102, 106)
    obs = [{"candle_index": 2, "time": candles[2].timestamp.isoformat(), "kind": "swing_high", "price": 105.0, "label": None}]
    zones = build_structure_zones(candles, obs, swing_right=2)
    assert len(zones) == 1
    assert zones[0]["status"] == "broken"
    assert zones[0]["high"] == 105.0
    assert zones[0]["end_time"] == candles[6].timestamp.isoformat()


def test_demand_broken_when_close_below_zone_low_after_confirmation() -> None:
    candles = [_c(0, 102, 103, 100, 101), _c(1, 101, 102, 98, 99), _c(2, 99, 100, 90, 92)]
    for j in range(3, 9):
        candles.append(_c(j, 92, 93, 91, 92))
    candles[7] = _c(7, 92, 93, 88, 89)
    obs = [{"candle_index": 2, "time": candles[2].timestamp.isoformat(), "kind": "swing_low", "price": 90.0, "label": "LL"}]
    zones = build_structure_zones(candles, obs, swing_right=2)
    assert len(zones) == 1
    assert zones[0]["type"] == "demand"
    assert zones[0]["low"] == 90.0
    assert zones[0]["status"] == "broken"
    assert zones[0]["end_time"] == candles[7].timestamp.isoformat()


def test_supply_active_when_no_close_break_after_confirmation() -> None:
    candles = [_c(j, 98, 102, 97, 99) for j in range(8)]
    obs = [{"candle_index": 3, "time": candles[3].timestamp.isoformat(), "kind": "swing_high", "price": 102.0, "label": None}]
    zones = build_structure_zones(candles, obs, swing_right=2)
    assert zones[0]["status"] == "active"
    assert zones[0]["end_time"] == candles[-1].timestamp.isoformat()


def test_no_break_counted_before_confirmation_window() -> None:
    """Close on bars <= candle_index + swing_right must not invalidate (scan starts after)."""
    # Pivot at 0: confirm ends at 0+2=2; first scan index 3. Bar 2 close pierces high but is ignored.
    candles = [
        _c(0, 98, 100, 95, 96),
        _c(1, 96, 97, 95, 96),
        _c(2, 96, 110, 95, 109),
        _c(3, 99, 100, 98, 99),
        _c(4, 99, 101, 98, 99),
    ]
    obs = [{"candle_index": 0, "time": candles[0].timestamp.isoformat(), "kind": "swing_high", "price": 100.0, "label": None}]
    zones = build_structure_zones(candles, obs, swing_right=2)
    assert len(zones) == 1
    assert zones[0]["high"] == 100.0
    assert zones[0]["status"] == "active"
    assert "close_broke_zone_after_confirmation" not in " ".join(zones[0]["evidence"])


def test_zone_dto_keys() -> None:
    candles = [_c(j, 98, 102, 97, 99) for j in range(6)]
    obs = [{"candle_index": 1, "time": candles[1].timestamp.isoformat(), "kind": "swing_low", "price": 97.0, "label": "HL"}]
    z = build_structure_zones(candles, obs, swing_right=2)[0]
    assert set(z.keys()) == {
        "zone_id",
        "type",
        "start_time",
        "end_time",
        "low",
        "high",
        "source_swing_time",
        "source_label",
        "confidence",
        "confidence_tier",
        "status",
        "evidence",
    }
