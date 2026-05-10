"""Run baseline review across multiple PulseX Phase 1 sample days."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from backend.app.pulsex.services.pulsex_baseline_review_service import PulseXBaselineReviewService


def main() -> None:
    """Generate baseline review report for provided or default sample fixtures."""
    parser = argparse.ArgumentParser(description="Run PulseX baseline review for multiple sample CSVs.")
    parser.add_argument(
        "samples",
        nargs="*",
        default=["data/nifty_1min_sample.csv", "data/nifty_1min_chop_sample.csv"],
        help="Sample CSV paths to include in baseline review.",
    )
    parser.add_argument(
        "--output",
        default="logs/pulsex_replay/baseline_review_report.json",
        help="Baseline review report output path.",
    )
    args = parser.parse_args()

    report = PulseXBaselineReviewService().review_samples(
        sample_csv_paths=args.samples,
        output_path=args.output,
    )
    print(f"Samples reviewed: {report['sample_count']}")
    print(f"Phase2-ready samples: {report['phase2_ready_sample_count']}")
    print(f"Output path: {args.output}")


if __name__ == "__main__":
    main()
