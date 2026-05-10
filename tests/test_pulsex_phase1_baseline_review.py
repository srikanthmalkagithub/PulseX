"""Integration tests for PulseX Phase 1 baseline review hardening."""

import json
from pathlib import Path

from backend.app.pulsex.services.pulsex_baseline_review_service import PulseXBaselineReviewService
from backend.app.pulsex.services.pulsex_replay_service import PulseXReplayService
from backend.app.pulsex.services.pulsex_validation_service import PulseXValidationService

TEST_TMP_DIR = Path("logs/test_tmp")
FORBIDDEN_FIELDS = {
    "BUY",
    "SELL",
    "WATCH_BUY",
    "WATCH_SELL",
    "CONFIRM_BUY",
    "CONFIRM_SELL",
    "entry",
    "exit",
    "order",
    "telegram",
}


def test_phase1_two_sample_baseline_review_and_field_safety() -> None:
    """Replay+validate two samples and create baseline report with safe contracts."""
    sample_a = Path("data/nifty_1min_sample.csv")
    sample_b = Path("data/nifty_1min_chop_sample.csv")

    replay_a = TEST_TMP_DIR / "baseline_sample_a_replay.json"
    replay_b = TEST_TMP_DIR / "baseline_sample_b_replay.json"
    validation_a = TEST_TMP_DIR / "baseline_sample_a_validation.json"
    validation_b = TEST_TMP_DIR / "baseline_sample_b_validation.json"
    baseline_report_out = TEST_TMP_DIR / "baseline_review_report.json"

    replay_service = PulseXReplayService()
    validation_service = PulseXValidationService()

    rows_a = replay_service.run(sample_a, output_path=replay_a, snapshot_output_path=TEST_TMP_DIR / "a_snapshot.json")
    rows_b = replay_service.run(sample_b, output_path=replay_b, snapshot_output_path=TEST_TMP_DIR / "b_snapshot.json")
    report_a = validation_service.validate(replay_a, output_path=validation_a)
    report_b = validation_service.validate(replay_b, output_path=validation_b)

    assert 0 <= report_a["validation_score"] <= 100
    assert 0 <= report_b["validation_score"] <= 100
    assert report_a["validation_score"] >= 70 or report_b["validation_score"] >= 70

    baseline_report = PulseXBaselineReviewService().review_samples(
        sample_csv_paths=[sample_a, sample_b],
        output_path=baseline_report_out,
    )
    assert baseline_report_out.exists()
    assert baseline_report["sample_count"] == 2
    assert len(baseline_report["samples"]) == 2

    for row in rows_a + rows_b:
        assert {
            "timestamp",
            "instrument",
            "close",
            "raw_regime",
            "regime",
            "stable_regime",
            "direction",
            "confidence",
            "scores",
            "reason",
            "diagnostics",
        } <= set(row.keys())

        row_blob = json.dumps(row).lower()
        for token in FORBIDDEN_FIELDS:
            assert token.lower() not in row_blob

    persisted = json.loads(baseline_report_out.read_text(encoding="utf-8"))
    assert persisted["sample_count"] == 2
