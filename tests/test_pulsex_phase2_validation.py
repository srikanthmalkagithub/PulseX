"""Tests for PulseX Phase 2 setup-validation service."""

from __future__ import annotations

import json
from pathlib import Path

from backend.app.pulsex.services.pulsex_phase2_validation_service import PulseXPhase2ValidationService

TEST_TMP_DIR = Path("logs/test_tmp")


def _sample_row(
    *,
    timestamp: str,
    setup_type: str,
    confidence: int,
    confidence_band: str,
    candidates: list[str] | None = None,
    suppressed: list[str] | None = None,
) -> dict:
    return {
        "timestamp": timestamp,
        "instrument": "NIFTY",
        "close": 100.0,
        "setup": {
            "setup_type": setup_type,
            "setup_direction": "NEUTRAL" if setup_type == "NONE" else "BULLISH",
            "confidence": confidence,
            "reason": "placeholder",
            "diagnostics": {
                "candidate_setups": candidates if candidates is not None else [setup_type],
                "suppressed_setups": suppressed if suppressed is not None else [],
                "confidence_band": confidence_band,
            },
        },
    }


def test_phase2_validation_generates_report_with_required_fields() -> None:
    replay_path = TEST_TMP_DIR / "phase2_replay_result.json"
    output_path = TEST_TMP_DIR / "phase2_validation_report.json"
    rows = [
        _sample_row(
            timestamp="2026-04-24T09:15:00+05:30",
            setup_type="BREAKOUT_ATTEMPT",
            confidence=55,
            confidence_band="MEDIUM",
            candidates=["BREAKOUT_ATTEMPT", "RANGE_REJECTION"],
            suppressed=["RANGE_REJECTION"],
        ),
        _sample_row(
            timestamp="2026-04-24T09:16:00+05:30",
            setup_type="BREAKOUT_CONFIRMED",
            confidence=82,
            confidence_band="HIGH",
        ),
        _sample_row(
            timestamp="2026-04-24T09:17:00+05:30",
            setup_type="FAILED_BREAKOUT",
            confidence=71,
            confidence_band="HIGH",
        ),
        _sample_row(
            timestamp="2026-04-24T09:18:00+05:30",
            setup_type="PULLBACK",
            confidence=45,
            confidence_band="MEDIUM",
        ),
        _sample_row(
            timestamp="2026-04-24T09:19:00+05:30",
            setup_type="NONE",
            confidence=10,
            confidence_band="LOW",
        ),
    ]
    replay_path.parent.mkdir(parents=True, exist_ok=True)
    replay_path.write_text(json.dumps(rows), encoding="utf-8")

    report = PulseXPhase2ValidationService().validate_phase2(replay_result_path=replay_path, output_path=output_path)

    assert output_path.exists()
    assert "setup_distribution" in report
    assert "setup_frequency" in report
    assert "average_run_length" in report
    assert "transition_stats" in report
    assert "conflict_stats" in report
    assert "confidence_distribution" in report
    assert "scores" in report
    assert 0 <= report["scores"]["overall"] <= 100
    assert isinstance(report["phase3_ready"], bool)


def test_phase2_validation_handles_small_dataset_without_crash() -> None:
    replay_path = TEST_TMP_DIR / "phase2_replay_small.json"
    output_path = TEST_TMP_DIR / "phase2_validation_small.json"
    rows = [
        _sample_row(
            timestamp="2026-04-24T09:15:00+05:30",
            setup_type="NONE",
            confidence=0,
            confidence_band="LOW",
        )
    ]
    replay_path.parent.mkdir(parents=True, exist_ok=True)
    replay_path.write_text(json.dumps(rows), encoding="utf-8")

    report = PulseXPhase2ValidationService().validate_phase2(replay_result_path=replay_path, output_path=output_path)

    assert output_path.exists()
    assert report["row_count"] == 1
    assert 0 <= report["scores"]["overall"] <= 100
    assert report["average_run_length"] >= 0
