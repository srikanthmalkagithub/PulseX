"""Kite provider wrapper using centralized settings."""

from __future__ import annotations

from typing import Any

from backend.app.config.settings import get_settings
from backend.app.services.kite_auth_service import KiteAuthService


class KiteProvider:
    """Thin provider client wrapper with explicit token guard."""

    def __init__(self) -> None:
        settings = get_settings()
        if not settings.kite_api_key:
            raise ValueError("KITE_API_KEY missing in .env")
        if not settings.is_access_token_present():
            raise ValueError("Kite access token missing or expired. Run scripts/kite_auth_login.py")
        if not KiteAuthService().validate_access_token():
            raise ValueError("Kite access token missing or expired. Run scripts/kite_auth_login.py")
        try:
            from kiteconnect import KiteConnect
        except Exception as exc:
            raise RuntimeError("kiteconnect package is not installed") from exc
        client = KiteConnect(api_key=settings.kite_api_key)
        client.set_access_token(settings.kite_access_token)
        self._client: Any = client

    @property
    def client(self) -> Any:
        return self._client
