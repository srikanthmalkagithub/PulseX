"""Centralized environment settings loader for PulseX."""

from __future__ import annotations

import os
from dataclasses import dataclass
from datetime import datetime
from functools import lru_cache
from pathlib import Path


def _load_dotenv_safely() -> None:
    try:
        from dotenv import load_dotenv

        root = Path(__file__).resolve().parents[3]
        load_dotenv(root / ".env")
    except Exception:
        # Keep settings functional even when python-dotenv is unavailable.
        return


def _parse_dt(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        return datetime.fromisoformat(value)
    except ValueError:
        return None


@dataclass(frozen=True)
class Settings:
    kite_api_key: str = ""
    kite_api_secret: str = ""
    kite_access_token: str = ""
    kite_access_token_generated_at: datetime | None = None
    snapshot_provider_mode: str = "mock"
    instrument_key: str = "NIFTY"
    env: str = "dev"

    def is_kite_enabled(self) -> bool:
        return self.snapshot_provider_mode.lower().strip() == "kite"

    def is_access_token_present(self) -> bool:
        return bool(self.kite_access_token.strip())


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    _load_dotenv_safely()
    return Settings(
        kite_api_key=os.getenv("KITE_API_KEY", ""),
        kite_api_secret=os.getenv("KITE_API_SECRET", ""),
        kite_access_token=os.getenv("KITE_ACCESS_TOKEN", ""),
        kite_access_token_generated_at=_parse_dt(os.getenv("KITE_ACCESS_TOKEN_GENERATED_AT")),
        snapshot_provider_mode=os.getenv("SNAPSHOT_PROVIDER_MODE", "mock"),
        instrument_key=os.getenv("INSTRUMENT_KEY", "NIFTY"),
        env=os.getenv("ENV", "dev"),
    )
