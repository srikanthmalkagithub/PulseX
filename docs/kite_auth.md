# Kite Auth Workflow

Centralized Kite auth + `.env` configuration for PulseX.

## One-Time Setup

1. Copy `.env.example` to `.env` (already scaffolded in repo root).
2. Fill:
   - `KITE_API_KEY`
   - `KITE_API_SECRET`
3. Set provider mode if needed:
   - `SNAPSHOT_PROVIDER_MODE=mock` or `kite`

## Daily Workflow

Kite requires manual daily login.

1. Run:
   - `python scripts/kite_auth_login.py`
2. Open printed login URL, login to Kite, copy `request_token` from redirect URL.
3. Paste token into CLI prompt.
4. Start backend and UI.

## Validate Token

Run:

- `python scripts/kite_validate_token.py`

Output:
- `VALID` when token works
- `INVALID` when missing/expired/invalid

## Security Notes

- Never commit `.env`.
- Never log or share `KITE_ACCESS_TOKEN`.
- Keep `KITE_API_SECRET` only in `.env`.
