"""Replay validation script for PulseX Phase 1."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from backend.app.pulsex.services.pulsex_validation_service import PulseXValidationService


def main() -> None:
    """Generate validation_report.json from replay_result.json."""
    parser = argparse.ArgumentParser(description="Validate PulseX replay output.")
    parser.add_argument("replay_result_path", help="Path to replay_result.json")
    parser.add_argument(
        "--output",
        default="logs/pulsex_replay/validation_report.json",
        help="Path to write validation report JSON.",
    )
    args = parser.parse_args()

    report = PulseXValidationService().validate(
        replay_result_path=args.replay_result_path,
        output_path=args.output,
    )
    print(f"Validation score: {report['validation_score']}")
    print(f"Output path: {args.output}")


if __name__ == "__main__":
    main()
