"""Live capture adapter interface for PulseX Phase 1."""

from __future__ import annotations

import os
from dataclasses import dataclass
from datetime import datetime
from typing import Protocol
from zoneinfo import ZoneInfo

from backend.app.config.settings import get_settings
from backend.app.providers.kite_provider import KiteProvider
from backend.app.pulsex.data.tick_model import Tick

IST = ZoneInfo("Asia/Kolkata")


class LiveTickSource(Protocol):
    """Interface for live tick providers."""

    def get_next_tick(self) -> Tick | None:
        """Return next live tick or None when no data is available."""


@dataclass(frozen=True)
class LiveModeConfig:
    """Configuration for selecting live tick source mode."""

    mode: str = "mock"
    instrument: str = "NIFTY"
    kite_access_token: str | None = None


class MockTickSource:
    """Credential-free deterministic tick source for local development."""

    def __init__(self, instrument: str = "NIFTY", base_price: float = 100.0) -> None:
        self._instrument = instrument
        self._price = base_price
        self._step = 0

    def get_next_tick(self) -> Tick:
        self._step += 1
        # Deterministic oscillation avoids random behavior in tests/dev.
        delta = 0.2 if self._step % 2 == 0 else -0.1
        self._price = round(self._price + delta, 2)
        return Tick(
            timestamp=datetime.now(tz=IST),
            instrument=self._instrument,
            price=self._price,
            volume=1,
            source="live_mock",
        )


class KiteTickSource:
    """Kite-mode source placeholder with safe credential checks."""

    def __init__(self, instrument: str, access_token: str | None) -> None:
        if not access_token:
            raise ValueError("kite access token missing or expired. Run scripts/kite_auth_login.py")
        self._instrument = instrument
        self._access_token = access_token
        self._provider = KiteProvider()

    def get_next_tick(self) -> Tick | None:
        """Phase 1 safe stub: integration deferred, returns no tick."""
        return None


def build_live_tick_source(config: LiveModeConfig | None = None) -> LiveTickSource:
    """Factory for selecting mock or kite live source safely."""
    settings = get_settings()
    effective = config or LiveModeConfig(
        mode=settings.snapshot_provider_mode or os.getenv("PULSEX_LIVE_MODE", "mock"),
        instrument=settings.instrument_key or os.getenv("PULSEX_INSTRUMENT", "NIFTY"),
        kite_access_token=settings.kite_access_token or os.getenv("KITE_ACCESS_TOKEN"),
    )
    mode = effective.mode.lower().strip()
    if mode == "mock":
        return MockTickSource(instrument=effective.instrument)
    if mode == "kite":
        return KiteTickSource(
            instrument=effective.instrument,
            access_token=effective.kite_access_token,
        )
    raise ValueError(f"unsupported live mode: {effective.mode}")
