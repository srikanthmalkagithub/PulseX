"""Tests for PulseX replay loading and replay service behavior."""

import json
from pathlib import Path

import pytest

from backend.app.pulsex.data.replay_loader import load_replay_candles
from backend.app.pulsex.services.pulsex_replay_service import PulseXReplayService
from backend.app.pulsex.services.pulsex_validation_service import PulseXValidationService

TEST_TMP_DIR = Path("logs/test_tmp")


def _write_csv(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content.strip() + "\n", encoding="utf-8")


def test_replay_loader_validates_required_columns() -> None:
    """Loader should fail when required CSV columns are missing."""
    csv_path = TEST_TMP_DIR / "missing_columns.csv"
    _write_csv(
        csv_path,
        """
timestamp,instrument,open,high,low,close
2026-04-24T09:15:00+05:30,NIFTY,100,101,99,100.5
""",
    )

    with pytest.raises(ValueError, match="missing required columns"):
        load_replay_candles(csv_path)


def test_replay_loader_sorts_and_rejects_duplicates() -> None:
    """Loader should sort by timestamp and reject duplicate timestamp+instrument."""
    csv_path = TEST_TMP_DIR / "duplicates.csv"
    _write_csv(
        csv_path,
        """
timestamp,instrument,open,high,low,close,volume
2026-04-24T09:16:00+05:30,NIFTY,101,102,100,101.5,10
2026-04-24T09:15:00+05:30,NIFTY,100,101,99,100.5,10
2026-04-24T09:15:00+05:30,NIFTY,100,101,99,100.5,10
""",
    )

    with pytest.raises(ValueError, match="duplicate candle"):
        load_replay_candles(csv_path)


def test_replay_service_writes_all_rows_deterministically() -> None:
    """Replay should write one row per candle and be deterministic across runs."""
    csv_path = TEST_TMP_DIR / "sample.csv"
    output_a = TEST_TMP_DIR / "a.json"
    output_b = TEST_TMP_DIR / "b.json"
    _write_csv(
        csv_path,
        """
timestamp,instrument,open,high,low,close,volume
2026-04-24T09:16:00+05:30,NIFTY,100.5,101.2,100.0,101.0,100
2026-04-24T09:15:00+05:30,NIFTY,100.0,101.0,99.8,100.5,100
2026-04-24T09:17:00+05:30,NIFTY,101.0,101.8,100.9,101.6,100
""",
    )

    service_a = PulseXReplayService()
    rows_a = service_a.run(csv_path, output_path=output_a)
    service_b = PulseXReplayService()
    rows_b = service_b.run(csv_path, output_path=output_b)

    assert len(rows_a) == 3
    assert rows_a == rows_b

    payload_a = json.loads(output_a.read_text(encoding="utf-8"))
    payload_b = json.loads(output_b.read_text(encoding="utf-8"))
    assert payload_a == payload_b
    assert [row["timestamp"] for row in payload_a] == [
        "2026-04-24T09:15:00+05:30",
        "2026-04-24T09:16:00+05:30",
        "2026-04-24T09:17:00+05:30",
    ]


def test_validation_service_generates_report_metrics() -> None:
    """Validation service should compute and persist expected report fields."""
    replay_result_path = TEST_TMP_DIR / "validation_replay_result.json"
    validation_output = TEST_TMP_DIR / "validation_report.json"
    replay_rows = [
        {"timestamp": "2026-04-24T09:15:00+05:30", "instrument": "NIFTY", "close": 100.0, "regime": "TREND_CONFIRMED", "direction": "BULLISH"},
        {"timestamp": "2026-04-24T09:16:00+05:30", "instrument": "NIFTY", "close": 101.0, "regime": "TREND_CONFIRMED", "direction": "BULLISH"},
        {"timestamp": "2026-04-24T09:17:00+05:30", "instrument": "NIFTY", "close": 102.0, "regime": "CHOP", "direction": "NEUTRAL"},
        {"timestamp": "2026-04-24T09:18:00+05:30", "instrument": "NIFTY", "close": 103.0, "regime": "TREND_CONFIRMED", "direction": "BULLISH"},
        {"timestamp": "2026-04-24T09:19:00+05:30", "instrument": "NIFTY", "close": 104.0, "regime": "TREND_CONFIRMED", "direction": "BULLISH"},
        {"timestamp": "2026-04-24T09:20:00+05:30", "instrument": "NIFTY", "close": 105.0, "regime": "TREND_CONFIRMED", "direction": "BULLISH"},
        {"timestamp": "2026-04-24T09:21:00+05:30", "instrument": "NIFTY", "close": 106.0, "regime": "TREND_CONFIRMED", "direction": "BULLISH"},
        {"timestamp": "2026-04-24T09:22:00+05:30", "instrument": "NIFTY", "close": 107.0, "regime": "TREND_CONFIRMED", "direction": "BULLISH"},
    ]
    replay_result_path.parent.mkdir(parents=True, exist_ok=True)
    replay_result_path.write_text(json.dumps(replay_rows), encoding="utf-8")

    report = PulseXValidationService().validate(replay_result_path, output_path=validation_output)
    assert validation_output.exists()
    assert report["row_count"] == 8
    assert "TREND_CONFIRMED" in report["regime_distribution_percent"]
    assert "CHOP" in report["regime_distribution_percent"]
    assert report["bad_flips"] >= 1
    assert 0 <= report["validation_score"] <= 100
