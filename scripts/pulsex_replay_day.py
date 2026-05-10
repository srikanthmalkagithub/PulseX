"""Replay runner script for PulseX Phase 1."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from backend.app.pulsex.services.pulsex_replay_service import PulseXReplayService


def main() -> None:
    """Run sequential replay and write deterministic replay_result.json."""
    parser = argparse.ArgumentParser(description="Run PulseX replay on a CSV day file.")
    parser.add_argument("csv_path", help="Path to replay CSV file.")
    parser.add_argument(
        "--output",
        default="logs/pulsex_replay/replay_result.json",
        help="Path for replay result JSON output.",
    )
    args = parser.parse_args()

    service = PulseXReplayService()
    rows = service.run(csv_path=args.csv_path, output_path=args.output)
    print(f"Replay rows written: {len(rows)}")
    print(f"Output path: {args.output}")


if __name__ == "__main__":
    main()
