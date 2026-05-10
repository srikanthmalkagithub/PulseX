"""Regime hysteresis utilities for PulseX Phase 1."""

from __future__ import annotations


class RegimeHysteresis:
    """Apply a 2-candle confirmation before changing stable regime."""

    def __init__(self, confirmation_candles: int = 2) -> None:
        if confirmation_candles <= 0:
            raise ValueError("confirmation_candles must be positive")
        self._confirmation_candles = confirmation_candles
        self._stable_regime: str | None = None
        self._pending_regime: str | None = None
        self._pending_count = 0

    def update(self, raw_regime: str) -> str:
        """Return stable regime after applying hysteresis logic."""
        if self._stable_regime is None:
            self._stable_regime = raw_regime
            return raw_regime

        if raw_regime == self._stable_regime:
            self._pending_regime = None
            self._pending_count = 0
            return self._stable_regime

        if raw_regime == self._pending_regime:
            self._pending_count += 1
        else:
            self._pending_regime = raw_regime
            self._pending_count = 1

        if self._pending_count >= self._confirmation_candles:
            self._stable_regime = raw_regime
            self._pending_regime = None
            self._pending_count = 0
        return self._stable_regime
