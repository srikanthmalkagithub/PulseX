"""
Supply / demand zones from confirmed swing observations only (M13).

Zone bounds use the **source swing candle's full bar range** (wick range: ``low`` .. ``high``).

Status uses **close-only** breaks, evaluated only on bars **strictly after** the swing is
confirmed (index ``> candle_index + swing_right``), so confirmation candles cannot
invalidate a zone using future information.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any, Literal

from backend.app.pulsex.data.candle_model import Candle

ZoneType = Literal["supply", "demand"]
ZoneStatus = Literal["active", "broken"]


def _zone_row(
    *,
    zone_id: str,
    zone_type: ZoneType,
    start_time: str,
    end_time: str,
    low: float,
    high: float,
    source_swing_time: str,
    source_label: str | None,
    status: ZoneStatus,
    evidence: list[str],
) -> dict[str, Any]:
    return {
        "zone_id": zone_id,
        "type": zone_type,
        "start_time": start_time,
        "end_time": end_time,
        "low": float(low),
        "high": float(high),
        "source_swing_time": source_swing_time,
        "source_label": source_label,
        "confidence": 100,
        "status": status,
        "evidence": evidence,
    }


def build_structure_zones(
    candles: Sequence[Candle],
    observations: Sequence[dict[str, Any]],
    swing_right: int,
) -> list[dict[str, Any]]:
    """
    One zone per swing observation (``swing_high`` → supply, ``swing_low`` → demand).

    **Width:** ``low`` / ``high`` taken from ``candles[candle_index]`` (entire bar).

    **Broken:**
    - supply: first ``close > zone.high`` on a bar after confirmation
    - demand: first ``close < zone.low`` on a bar after confirmation

    **end_time:** break bar if broken, else last candle in ``candles``.
    """
    n = len(candles)
    if n == 0 or swing_right < 0:
        return []

    last_ts = candles[-1].timestamp.isoformat()
    zones: list[dict[str, Any]] = []
    base_evidence = [
        "bounds_from_source_candle_ohlc",
        "confirmed_swing_observation",
    ]

    for obs in observations:
        kind = obs.get("kind")
        if kind not in ("swing_high", "swing_low"):
            continue
        ci = obs.get("candle_index")
        if not isinstance(ci, int) or ci < 0 or ci >= n:
            continue
        st = obs.get("time")
        if not isinstance(st, str) or not st:
            continue

        src = candles[ci]
        z_low = float(src.low)
        z_high = float(src.high)
        if z_high < z_low:
            continue

        zone_type: ZoneType = "supply" if kind == "swing_high" else "demand"
        zone_id = f"{zone_type}-{ci}-{kind}"
        raw_l = obs.get("label")
        src_label_out: str | None = raw_l if isinstance(raw_l, str) else None

        confirm_last = ci + swing_right
        first_break_scan = confirm_last + 1
        status: ZoneStatus = "active"
        end_ts = last_ts

        if first_break_scan < n:
            for t in range(first_break_scan, n):
                cl = candles[t].close
                if zone_type == "supply" and cl > z_high:
                    status = "broken"
                    end_ts = candles[t].timestamp.isoformat()
                    break
                if zone_type == "demand" and cl < z_low:
                    status = "broken"
                    end_ts = candles[t].timestamp.isoformat()
                    break

        ev = list(base_evidence)
        if status == "broken":
            ev.append("close_broke_zone_after_confirmation")

        zones.append(
            _zone_row(
                zone_id=zone_id,
                zone_type=zone_type,
                start_time=st,
                end_time=end_ts,
                low=z_low,
                high=z_high,
                source_swing_time=st,
                source_label=src_label_out,
                status=status,
                evidence=ev,
            )
        )

    return zones
