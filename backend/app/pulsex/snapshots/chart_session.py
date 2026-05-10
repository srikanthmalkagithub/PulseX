"""Trading-day session identity for chart-side state (M9 marker history reset)."""

from __future__ import annotations

from datetime import datetime
from zoneinfo import ZoneInfo

from backend.app.pulsex.data.candle_model import Candle

# NIFTY cash session calendar day in IST (aligned with typical India market charts).
CHART_SESSION_TZ = ZoneInfo("Asia/Kolkata")


def chart_marker_session_key(candle: Candle) -> str:
    """ISO calendar date ``YYYY-MM-DD`` in ``Asia/Kolkata`` for the candle's timestamp."""
    return candle.timestamp.astimezone(CHART_SESSION_TZ).date().isoformat()


def chart_marker_session_changed(prior_key: str | None, candle: Candle) -> tuple[str, bool]:
    """
    Return (new_session_key, reset_history).

    ``reset_history`` is True when the prior key existed and differs from the new key
    (new trading day / session boundary). First observation never resets (empty history).
    """
    new_key = chart_marker_session_key(candle)
    if prior_key is None:
        return new_key, False
    return new_key, prior_key != new_key
