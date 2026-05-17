"""Process-local registry for PulseX live runner visibility."""

from __future__ import annotations

from backend.app.pulsex.services.pulsex_live_runner_service import PulseXLiveRunnerService

_live_runner: PulseXLiveRunnerService | None = None


def set_live_runner(runner: PulseXLiveRunnerService | None) -> None:
    """Set or clear the singleton live runner handle."""
    global _live_runner
    _live_runner = runner


def get_live_runner() -> PulseXLiveRunnerService | None:
    """Return current live runner handle, if configured."""
    return _live_runner
