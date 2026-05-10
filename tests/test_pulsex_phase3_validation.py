"""Tests for PulseX Phase 3 decision-validation service."""

from __future__ import annotations

import json
from pathlib import Path

from backend.app.pulsex.services.pulsex_phase3_validation_service import PulseXPhase3ValidationService

TEST_TMP_DIR = Path("logs/test_tmp")


def _decision_row(
    *,
    timestamp: str,
    decision: str,
    direction: str,
    confidence: int,
    setup_confidence_band: str,
    decision_blocked: bool = False,
    block_rule_id: str = "",
) -> dict:
    return {
        "timestamp": timestamp,
        "instrument": "NIFTY",
        "close": 100.0,
        "decision": {
            "decision": decision,
            "direction": direction,
            "confidence": confidence,
            "reason": "placeholder",
            "diagnostics": {
                "decision_blocked": decision_blocked,
                "block_rule_id": block_rule_id,
                "setup_confidence": confidence,
                "setup_confidence_band": setup_confidence_band,
            },
        },
    }


def test_phase3_validation_creates_report_and_required_fields() -> None:
    replay_path = TEST_TMP_DIR / "phase3_replay_result.json"
    output_path = TEST_TMP_DIR / "phase3_validation_report.json"
    rows = [
        _decision_row(
            timestamp="2026-04-24T09:15:00+05:30",
            decision="WATCH_BUY",
            direction="BULLISH",
            confidence=65,
            setup_confidence_band="MEDIUM",
        ),
        _decision_row(
            timestamp="2026-04-24T09:16:00+05:30",
            decision="BUY",
            direction="BULLISH",
            confidence=82,
            setup_confidence_band="HIGH",
        ),
        _decision_row(
            timestamp="2026-04-24T09:17:00+05:30",
            decision="WATCH_SELL",
            direction="BEARISH",
            confidence=62,
            setup_confidence_band="MEDIUM",
            decision_blocked=True,
            block_rule_id="CONTRADICTORY_TREND_BLOCK",
        ),
        _decision_row(
            timestamp="2026-04-24T09:18:00+05:30",
            decision="NO_TRADE",
            direction="NEUTRAL",
            confidence=0,
            setup_confidence_band="LOW",
        ),
    ]
    replay_path.parent.mkdir(parents=True, exist_ok=True)
    replay_path.write_text(json.dumps(rows), encoding="utf-8")

    report = PulseXPhase3ValidationService().validate_phase3(replay_result_path=replay_path, output_path=output_path)

    assert output_path.exists()
    assert "decision_distribution" in report
    assert "decision_frequency" in report
    assert "trade_density" in report
    assert "churn_rate" in report
    assert "stability_metrics" in report
    assert "blocked_decisions" in report
    assert "confirmation_quality" in report
    assert "confidence_distribution" in report
    assert "scores" in report
    assert 0 <= report["scores"]["overall"] <= 100
    assert isinstance(report["production_ready"], bool)


def test_phase3_validation_handles_small_dataset_without_crash() -> None:
    replay_path = TEST_TMP_DIR / "phase3_replay_small.json"
    output_path = TEST_TMP_DIR / "phase3_validation_small.json"
    rows = [
        _decision_row(
            timestamp="2026-04-24T09:15:00+05:30",
            decision="NO_TRADE",
            direction="NEUTRAL",
            confidence=0,
            setup_confidence_band="LOW",
        )
    ]
    replay_path.parent.mkdir(parents=True, exist_ok=True)
    replay_path.write_text(json.dumps(rows), encoding="utf-8")

    report = PulseXPhase3ValidationService().validate_phase3(replay_result_path=replay_path, output_path=output_path)
    assert output_path.exists()
    assert report["row_count"] == 1
    assert 0 <= report["scores"]["overall"] <= 100
