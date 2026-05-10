"""Live capture runner for PulseX Phase 1."""

from __future__ import annotations

import argparse

from backend.app.pulsex.services.pulsex_live_service import LiveModeConfig, build_live_tick_source


def main() -> None:
    """Run safe mock/kite live adapter and print sample ticks."""
    parser = argparse.ArgumentParser(description="Run PulseX live capture adapter.")
    parser.add_argument("--mode", default="mock", choices=["mock", "kite"], help="Live mode to run.")
    parser.add_argument("--instrument", default="NIFTY", help="Instrument symbol.")
    parser.add_argument("--kite-token", default=None, help="Kite access token (required for kite mode).")
    parser.add_argument("--count", type=int, default=3, help="Number of ticks to poll.")
    args = parser.parse_args()

    source = build_live_tick_source(
        LiveModeConfig(
            mode=args.mode,
            instrument=args.instrument,
            kite_access_token=args.kite_token,
        )
    )
    for _ in range(max(1, args.count)):
        tick = source.get_next_tick()
        if tick is None:
            print("No live tick available in current mode.")
            continue
        print(tick.to_dict())


if __name__ == "__main__":
    main()
