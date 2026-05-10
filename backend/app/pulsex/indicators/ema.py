"""EMA indicator helpers for PulseX Phase 1."""

from __future__ import annotations


def ema(values: list[float], period: int) -> list[float]:
    """Compute full EMA series for the provided values."""
    if period <= 0:
        raise ValueError("period must be positive")
    if not values:
        return []

    alpha = 2.0 / (period + 1)
    ema_values = [values[0]]
    for value in values[1:]:
        previous = ema_values[-1]
        ema_values.append((value - previous) * alpha + previous)
    return ema_values


def latest_ema(values: list[float], period: int) -> float | None:
    """Return the latest EMA value, or None for empty input."""
    if not values:
        return None
    return ema(values, period)[-1]
