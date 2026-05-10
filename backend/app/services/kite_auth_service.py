"""Centralized Kite auth service with safe token persistence."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from backend.app.config.settings import get_settings


@dataclass(frozen=True)
class KiteSessionResult:
    access_token: str
    generated_at: datetime


class KiteAuthService:
    """Safe helper for daily Kite auth/token validation workflow."""

    def __init__(self, env_path: str | Path | None = None) -> None:
        self._env_path = Path(env_path) if env_path is not None else Path(__file__).resolve().parents[3] / ".env"

    def _kite_client(self) -> Any:
        settings = get_settings()
        if not settings.kite_api_key:
            raise ValueError("KITE_API_KEY missing in .env")
        try:
            from kiteconnect import KiteConnect
        except Exception as exc:
            raise RuntimeError("kiteconnect package is not installed") from exc
        return KiteConnect(api_key=settings.kite_api_key)

    def get_login_url(self) -> str:
        client = self._kite_client()
        return str(client.login_url())

    def generate_session(self, request_token: str) -> KiteSessionResult:
        settings = get_settings()
        if not settings.kite_api_secret:
            raise ValueError("KITE_API_SECRET missing in .env")
        client = self._kite_client()
        data = client.generate_session(request_token=request_token.strip(), api_secret=settings.kite_api_secret)
        token = str(data.get("access_token", "")).strip()
        if not token:
            raise RuntimeError("Kite session did not return access_token")
        return KiteSessionResult(access_token=token, generated_at=datetime.now(timezone.utc))

    def persist_access_token(self, access_token: str, generated_at: datetime) -> None:
        self._upsert_env_key("KITE_ACCESS_TOKEN", access_token.strip())
        self._upsert_env_key("KITE_ACCESS_TOKEN_GENERATED_AT", generated_at.isoformat())

    def load_access_token(self) -> str:
        return get_settings().kite_access_token

    def validate_access_token(self) -> bool:
        token = self.load_access_token().strip()
        if not token:
            return False
        client = self._kite_client()
        client.set_access_token(token)
        try:
            _ = client.profile()
            return True
        except Exception:
            return False

    def _upsert_env_key(self, key: str, value: str) -> None:
        self._env_path.parent.mkdir(parents=True, exist_ok=True)
        if self._env_path.exists():
            lines = self._env_path.read_text(encoding="utf-8").splitlines()
        else:
            lines = []
        updated = False
        out: list[str] = []
        for line in lines:
            stripped = line.strip()
            if stripped.startswith(f"{key}="):
                out.append(f"{key}={value}")
                updated = True
            else:
                out.append(line)
        if not updated:
            out.append(f"{key}={value}")
        self._env_path.write_text("\n".join(out) + "\n", encoding="utf-8")
