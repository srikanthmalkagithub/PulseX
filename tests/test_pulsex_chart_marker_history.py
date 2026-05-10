"""M8 — bounded server-side chart marker history (pure helpers)."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest

from backend.app.pulsex.snapshots.chart_markers import (
    DEFAULT_CHART_MARKER_HISTORY_MAX,
    accumulate_chart_marker_history,
    chart_marker_identity,
)


def _m(time: str, decision_type: str) -> dict:
    return {
        "time": time,
        "position": "belowBar",
        "shape": "arrowUp",
        "label": decision_type,
        "decision_type": decision_type,
        "confidence": 1,
        "reason": "r",
        "evidence": [],
    }


def test_accumulate_appends_distinct_steps() -> None:
    prior: list[dict] = []
    a = _m("2026-04-24T09:15:00+05:30", "BUY")
    b = _m("2026-04-24T09:16:00+05:30", "SELL")
    h1 = accumulate_chart_marker_history(prior, [a])
    assert h1 == [a]
    h2 = accumulate_chart_marker_history(h1, [b])
    assert len(h2) == 2
    assert h2[0] == a
    assert h2[1] == b


def test_accumulate_same_timestamp_different_types_both_kept() -> None:
    t = "2026-04-24T09:15:00+05:30"
    buy = _m(t, "BUY")
    watch = _m(t, "WATCH_BUY")
    h = accumulate_chart_marker_history([], [buy])
    h = accumulate_chart_marker_history(h, [watch])
    assert len(h) == 2
    assert chart_marker_identity(buy) != chart_marker_identity(watch)


def test_accumulate_suppresses_duplicate_time_and_decision_type() -> None:
    m = _m("2026-04-24T09:15:00+05:30", "BUY")
    h1 = accumulate_chart_marker_history([], [m])
    h2 = accumulate_chart_marker_history(h1, [dict(m)])
    assert len(h2) == 1
    assert h2[0]["time"] == m["time"]


def test_accumulate_empty_step_leaves_prior_unchanged() -> None:
    m = _m("2026-04-24T09:15:00+05:30", "BUY")
    h = accumulate_chart_marker_history([], [m])
    h2 = accumulate_chart_marker_history(h, [])
    assert h2 == [m]


def test_accumulate_trims_to_max_markers_keeps_most_recent() -> None:
    ist = timezone(timedelta(hours=5, minutes=30))
    start = datetime(2026, 4, 24, 9, 15, tzinfo=ist)
    prior: list[dict] = []
    for i in range(DEFAULT_CHART_MARKER_HISTORY_MAX + 5):
        ts = (start + timedelta(minutes=i)).isoformat()
        prior = accumulate_chart_marker_history(
            prior,
            [_m(ts, "BUY")],
            max_markers=DEFAULT_CHART_MARKER_HISTORY_MAX,
        )
    assert len(prior) == DEFAULT_CHART_MARKER_HISTORY_MAX
    assert prior[0]["time"] == (start + timedelta(minutes=5)).isoformat()
    assert prior[-1]["time"] == (start + timedelta(minutes=DEFAULT_CHART_MARKER_HISTORY_MAX + 4)).isoformat()


def test_accumulate_max_markers_must_be_positive() -> None:
    with pytest.raises(ValueError, match="max_markers"):
        accumulate_chart_marker_history([], [_m("2026-04-24T09:15:00+05:30", "BUY")], max_markers=0)
