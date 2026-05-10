"""Baseline review service for multiple PulseX Phase 1 samples."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from backend.app.pulsex.services.pulsex_replay_service import PulseXReplayService
from backend.app.pulsex.services.pulsex_validation_service import PulseXValidationService
from backend.app.pulsex.storage.snapshot_writer import atomic_write_json

DEFAULT_BASELINE_REPORT_OUTPUT = Path("logs/pulsex_replay/baseline_review_report.json")


class PulseXBaselineReviewService:
    """Runs replay+validation across fixtures and summarizes baseline health."""

    def __init__(self) -> None:
        self._replay = PulseXReplayService()
        self._validation = PulseXValidationService()

    def review_samples(
        self,
        sample_csv_paths: list[str | Path],
        output_path: str | Path = DEFAULT_BASELINE_REPORT_OUTPUT,
    ) -> dict[str, Any]:
        if not sample_csv_paths:
            raise ValueError("at least one sample csv path is required")

        summaries: list[dict[str, Any]] = []
        ready_count = 0
        base_dir = Path(output_path).parent
        base_dir.mkdir(parents=True, exist_ok=True)

        for sample_path in sample_csv_paths:
            csv_path = Path(sample_path)
            sample_name = csv_path.stem
            replay_out = base_dir / f"{sample_name}_replay_result.json"
            snapshot_out = base_dir / f"{sample_name}_latest_snapshot.json"
            validation_out = base_dir / f"{sample_name}_validation_report.json"

            rows = self._replay.run(csv_path=csv_path, output_path=replay_out, snapshot_output_path=snapshot_out)
            report = self._validation.validate(replay_result_path=replay_out, output_path=validation_out)

            if report["phase2_ready"]:
                ready_count += 1
            summaries.append(
                {
                    "sample_name": sample_name,
                    "total_rows": len(rows),
                    "validation_score": report["validation_score"],
                    "phase2_ready": report["phase2_ready"],
                    "regime_distribution": report["regime_distribution_percent"],
                    "average_run_length": report["average_run_length"],
                    "noise_score_per_100": report["noise_score"],
                    "bad_flip_count": report["bad_flips"],
                    "notes_recommendation": (
                        "baseline_acceptable" if report["phase2_ready"] else "improve_phase1_stability"
                    ),
                }
            )

        baseline_report = {
            "sample_count": len(sample_csv_paths),
            "phase2_ready_sample_count": ready_count,
            "all_samples_phase2_ready": ready_count == len(sample_csv_paths),
            "samples": summaries,
            "overall_recommendation": (
                "proceed_to_phase2" if ready_count >= 1 else "do_not_proceed_to_phase2"
            ),
        }
        atomic_write_json(output_path, baseline_report)
        return baseline_report
