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
ConfidenceTier = Literal["LOW", "MEDIUM", "HIGH"]

_TIER_RANK: dict[str, int] = {"LOW": 0, "MEDIUM": 1, "HIGH": 2}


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
    confidence_tier: ConfidenceTier = "MEDIUM",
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
        "confidence_tier": confidence_tier,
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
        tier: ConfidenceTier = "MEDIUM"
        raw_tier = obs.get("confidence_tier")
        if isinstance(raw_tier, str) and raw_tier in _TIER_RANK:
            tier = raw_tier  # type: ignore[assignment]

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
                confidence_tier=tier,
            )
        )

    return zones


def _zone_pivot_sort_key(zone: dict[str, Any]) -> tuple[int, str]:
    zid = str(zone.get("zone_id", ""))
    parts = zid.split("-")
    try:
        if len(parts) >= 4 and parts[1] == "merged":
            return int(parts[2]), zid
        return int(parts[1]), zid
    except (IndexError, ValueError):
        return 10**9, zid


def _merge_zone_tier(a: str, b: str) -> ConfidenceTier:
    ta = _TIER_RANK.get(a, 1)
    tb = _TIER_RANK.get(b, 1)
    best = max(ta, tb)
    for name, rank in _TIER_RANK.items():
        if rank == best:
            return name  # type: ignore[return-value]
    return "MEDIUM"


def _merge_two_zone_rows(a: dict[str, Any], b: dict[str, Any]) -> dict[str, Any]:
    low = min(float(a["low"]), float(b["low"]))
    high = max(float(a["high"]), float(b["high"]))
    start_time = min(str(a["start_time"]), str(b["start_time"]))
    end_time = max(str(a["end_time"]), str(b["end_time"]))
    status: ZoneStatus = "active" if a.get("status") == "active" or b.get("status") == "active" else "broken"
    ap = str(a.get("zone_id", "")).split("-")
    bp = str(b.get("zone_id", "")).split("-")
    try:
        ai = int(ap[2]) if len(ap) >= 4 and ap[1] == "merged" else int(ap[1])
    except (ValueError, IndexError):
        ai = 0
    try:
        bi = int(bp[2]) if len(bp) >= 4 and bp[1] == "merged" else int(bp[1])
    except (ValueError, IndexError):
        bi = 0
    lo_i, hi_i = (ai, bi) if ai <= bi else (bi, ai)
    ztype = str(a.get("type"))
    zone_id = f"{ztype}-merged-{lo_i}-{hi_i}"
    ev = list(a.get("evidence", [])) + list(b.get("evidence", [])) + ["merged_overlapping_nearby_zones"]
    tier = _merge_zone_tier(str(a.get("confidence_tier", "MEDIUM")), str(b.get("confidence_tier", "MEDIUM")))
    return _zone_row(
        zone_id=zone_id,
        zone_type=ztype,  # type: ignore[arg-type]
        start_time=start_time,
        end_time=end_time,
        low=low,
        high=high,
        source_swing_time=str(a.get("source_swing_time", "")),
        source_label=a.get("source_label") if isinstance(a.get("source_label"), str) else None,
        status=status,
        evidence=ev,
        confidence_tier=tier,
    )


def merge_overlapping_zones(
    zones: list[dict[str, Any]],
    *,
    max_pivot_index_gap: int = 3,
    min_height_overlap_ratio: float = 0.45,
) -> list[dict[str, Any]]:
    """
    M22: merge same-type zones whose pivot indices are close and vertical ranges overlap meaningfully.
    """
    if len(zones) < 2:
        return list(zones)
    ordered = sorted(zones, key=_zone_pivot_sort_key)
    out: list[dict[str, Any]] = []
    i = 0
    while i < len(ordered):
        cur = dict(ordered[i])
        j = i + 1
        while j < len(ordered):
            nxt = ordered[j]
            if nxt.get("type") != cur.get("type"):
                break
            k_cur = _zone_pivot_sort_key(cur)[0]
            k_nxt = _zone_pivot_sort_key(nxt)[0]
            if k_nxt - k_cur > max_pivot_index_gap:
                break
            lo = max(float(cur["low"]), float(nxt["low"]))
            hi = min(float(cur["high"]), float(nxt["high"]))
            overlap = hi - lo
            h1 = float(cur["high"]) - float(cur["low"])
            h2 = float(nxt["high"]) - float(nxt["low"])
            if overlap <= 0 or min(h1, h2) <= 0:
                break
            if overlap / min(h1, h2) < min_height_overlap_ratio:
                break
            cur = _merge_two_zone_rows(cur, nxt)
            j += 1
        out.append(cur)
        i = j
    return out
