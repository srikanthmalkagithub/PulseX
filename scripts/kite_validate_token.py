"""Validate current Kite access token from centralized settings."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from backend.app.services.kite_auth_service import KiteAuthService


def main() -> None:
    service = KiteAuthService()
    try:
        is_valid = service.validate_access_token()
        print("VALID" if is_valid else "INVALID")
    except Exception as exc:
        print(f"INVALID ({exc})")


if __name__ == "__main__":
    main()
