"""Phase 3 decision-validation script for PulseX."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from backend.app.pulsex.services.pulsex_phase3_validation_service import PulseXPhase3ValidationService


def main() -> None:
    """Generate phase3_decision_validation_report.json from replay_result.json."""
    parser = argparse.ArgumentParser(description="Validate PulseX Phase 3 decision quality.")
    parser.add_argument("replay_result_path", help="Path to replay_result.json")
    parser.add_argument(
        "--output",
        default="logs/pulsex_phase3/phase3_decision_validation_report.json",
        help="Path to write Phase 3 validation report JSON.",
    )
    args = parser.parse_args()

    report = PulseXPhase3ValidationService().validate_phase3(
        replay_result_path=args.replay_result_path,
        output_path=args.output,
    )
    print(f"Phase 3 validation score: {report['scores']['overall']}")
    print(f"Production ready: {report['production_ready']}")
    print(f"Output path: {args.output}")


if __name__ == "__main__":
    main()
