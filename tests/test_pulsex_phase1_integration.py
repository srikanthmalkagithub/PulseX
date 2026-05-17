"""Integration tests for PulseX Phase 1 replay flow."""

import json
from pathlib import Path

from backend.app.pulsex.schema import SNAPSHOT_SCHEMA_VERSION
from backend.app.pulsex.services.pulsex_replay_service import PulseXReplayService
from backend.app.pulsex.services.pulsex_snapshot_service import companion_chart_path
from backend.app.pulsex.intelligence.structure.swing_structure import STRUCTURE_BLOCK_SCHEMA
from backend.app.pulsex.snapshots.chart_composer import CHART_SCHEMA_VERSION
from backend.app.pulsex.snapshots.chart_markers import DEFAULT_CHART_MARKER_HISTORY_MAX
from backend.app.pulsex.services.pulsex_validation_service import PulseXValidationService

TEST_TMP_DIR = Path("logs/test_tmp")


def test_phase1_replay_integration_writes_replay_result() -> None:
    """Replay integration should produce replay_result rows for each candle."""
    csv_path = TEST_TMP_DIR / "integration_sample.csv"
    csv_path.parent.mkdir(parents=True, exist_ok=True)
    csv_path.write_text(
        "\n".join(
            [
                "timestamp,instrument,open,high,low,close,volume",
                "2026-04-24T09:15:00+05:30,NIFTY,100.0,101.0,99.8,100.5,100",
                "2026-04-24T09:16:00+05:30,NIFTY,100.5,101.4,100.4,101.2,120",
                "2026-04-24T09:17:00+05:30,NIFTY,101.2,102.0,101.0,101.8,140",
            ]
        )
        + "\n",
        encoding="utf-8",
    )
    output_path = TEST_TMP_DIR / "integration_replay_result.json"
    snapshot_path = TEST_TMP_DIR / "integration_latest_snapshot.json"

    rows = PulseXReplayService().run(
        csv_path=csv_path,
        output_path=output_path,
        snapshot_output_path=snapshot_path,
    )
    assert output_path.exists()
    assert snapshot_path.exists()
    assert len(rows) == 3

    payload = json.loads(output_path.read_text(encoding="utf-8"))
    assert len(payload) == 3
    assert payload[0]["instrument"] == "NIFTY"
    assert {"bull_trend", "bear_trend", "chop"} <= set(payload[0]["scores"].keys())
    assert {
        "candle_count",
        "last_candle_time",
        "snapshot_age_seconds",
        "vwap_available",
        "ema_available",
        "insufficient_data",
        "stale_data",
        "market_session_phase",
    } <= set(payload[0]["diagnostics"].keys())

    snapshot = json.loads(snapshot_path.read_text(encoding="utf-8"))
    assert {
        "schema_version",
        "timestamp",
        "instrument",
        "close",
        "regime",
        "direction",
        "confidence",
        "scores",
        "reason",
        "diagnostics",
    } <= set(snapshot.keys())
    assert snapshot["schema_version"] == SNAPSHOT_SCHEMA_VERSION
    assert snapshot["instrument"] == "NIFTY"
    assert snapshot["tuning_diagnostics"]["instrument"] == "NIFTY"
    assert snapshot["tuning_diagnostics"]["swing_spacing_bars"] == 4
    assert {
        "candle_count",
        "last_candle_time",
        "snapshot_age_seconds",
        "vwap_available",
        "ema_available",
        "insufficient_data",
        "stale_data",
        "market_session_phase",
    } <= set(snapshot["diagnostics"].keys())

    phase1_path = snapshot_path.parent / f"{snapshot_path.stem}_phase1{snapshot_path.suffix}"
    assert phase1_path.exists()
    snapshot_phase1 = json.loads(phase1_path.read_text(encoding="utf-8"))
    assert snapshot_phase1["schema_version"] == SNAPSHOT_SCHEMA_VERSION
    assert "setup" not in snapshot_phase1
    assert "decision" not in snapshot_phase1
    assert snapshot_phase1["regime"] == snapshot["regime"]

    chart_path = companion_chart_path(snapshot_path)
    assert chart_path.exists()
    chart = json.loads(chart_path.read_text(encoding="utf-8"))
    assert chart["schema_version"] == CHART_SCHEMA_VERSION
    assert chart["timeframe"] == "1m"
    assert len(chart["candles"]) == 3
    assert len(chart["overlays"]) == 3
    assert {o["series_id"] for o in chart["overlays"]} == {"vwap", "ema_20", "ema_50"}
    assert isinstance(chart["markers"], list)
    assert len(chart["markers"]) <= DEFAULT_CHART_MARKER_HISTORY_MAX
    for m in chart["markers"]:
        assert "time" in m and "position" in m and "decision_type" in m
    assert "structure" in chart
    assert chart["structure"]["schema"] == STRUCTURE_BLOCK_SCHEMA
    assert isinstance(chart["structure"]["observations"], list)
    assert "transitions" in chart["structure"]
    assert isinstance(chart["structure"]["transitions"], list)
    assert "zones" in chart["structure"]
    assert isinstance(chart["structure"]["zones"], list)
    assert "liquidity_events" in chart["structure"]
    assert isinstance(chart["structure"]["liquidity_events"], list)
    assert chart["tuning_diagnostics"]["instrument"] == "NIFTY"
    assert chart["structure"]["tuning_diagnostics"]["marker_dedupe_seconds"] == 20.0


def test_phase1_fixture_replay_and_validation_outputs() -> None:
    """Fixture CSV should produce replay and validation outputs with score interpretation."""
    fixture_path = Path("data/nifty_1min_sample.csv")
    replay_path = TEST_TMP_DIR / "fixture_replay_result.json"
    snapshot_path = TEST_TMP_DIR / "fixture_latest_snapshot.json"
    validation_path = TEST_TMP_DIR / "fixture_validation_report.json"

    rows = PulseXReplayService().run(
        csv_path=fixture_path,
        output_path=replay_path,
        snapshot_output_path=snapshot_path,
    )
    report = PulseXValidationService().validate(
        replay_result_path=replay_path,
        output_path=validation_path,
    )

    assert fixture_path.exists()
    assert replay_path.exists()
    assert snapshot_path.exists()
    assert validation_path.exists()
    assert len(rows) > 20
    assert 0 <= report["validation_score"] <= 100
    assert isinstance(report["phase2_ready"], bool)
    assert report["score_interpretation"] in {
        "ready_for_phase2",
        "stabilize_phase1_before_phase2",
    }
