"""Daily Kite login helper for generating and persisting access token."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from backend.app.services.kite_auth_service import KiteAuthService


def main() -> None:
    service = KiteAuthService()
    try:
        login_url = service.get_login_url()
    except Exception as exc:
        print(f"Unable to create Kite login URL: {exc}")
        return
    print("Open this Kite login URL in your browser:")
    print(login_url)
    print()
    request_token = input("Paste request_token from redirect URL: ").strip()
    if not request_token:
        print("No request_token provided.")
        return
    try:
        result = service.generate_session(request_token=request_token)
        service.persist_access_token(access_token=result.access_token, generated_at=result.generated_at)
        print("Kite access token saved to .env")
        print(f"Generated at: {result.generated_at.isoformat()}")
    except Exception as exc:
        print(f"Kite session generation failed: {exc}")


if __name__ == "__main__":
    main()
