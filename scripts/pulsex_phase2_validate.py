"""Phase 2 setup-validation script for PulseX."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from backend.app.pulsex.services.pulsex_phase2_validation_service import PulseXPhase2ValidationService


def main() -> None:
    """Generate phase2_validation_report.json from replay_result.json."""
    parser = argparse.ArgumentParser(description="Validate PulseX Phase 2 setup intelligence.")
    parser.add_argument("replay_result_path", help="Path to replay_result.json")
    parser.add_argument(
        "--output",
        default="logs/pulsex_phase2/phase2_validation_report.json",
        help="Path to write Phase 2 validation report JSON.",
    )
    args = parser.parse_args()

    report = PulseXPhase2ValidationService().validate_phase2(
        replay_result_path=args.replay_result_path,
        output_path=args.output,
    )
    print(f"Phase 2 validation score: {report['scores']['overall']}")
    print(f"Phase 3 ready: {report['phase3_ready']}")
    print(f"Output path: {args.output}")


if __name__ == "__main__":
    main()
