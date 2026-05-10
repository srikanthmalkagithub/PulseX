"""Tests for PulseX live adapter interface."""

import pytest

from backend.app.pulsex.services.pulsex_live_service import (
    KiteTickSource,
    LiveModeConfig,
    MockTickSource,
    build_live_tick_source,
)


def test_mock_tick_source_returns_ticks_without_credentials() -> None:
    """Mock mode should emit deterministic ticks safely."""
    source = MockTickSource(instrument="NIFTY", base_price=100.0)
    tick_a = source.get_next_tick()
    tick_b = source.get_next_tick()
    assert tick_a.instrument == "NIFTY"
    assert tick_a.source == "live_mock"
    assert tick_b.price != tick_a.price


def test_kite_mode_requires_access_token() -> None:
    """Kite mode should fail safely when token is missing."""
    with pytest.raises(ValueError, match="kite access token missing"):
        KiteTickSource(instrument="NIFTY", access_token=None)


def test_build_live_tick_source_selects_mock_by_default() -> None:
    """Factory should build mock source when mode is mock."""
    source = build_live_tick_source(LiveModeConfig(mode="mock", instrument="NIFTY"))
    assert isinstance(source, MockTickSource)


def test_build_live_tick_source_rejects_unsupported_mode() -> None:
    """Factory should reject unknown live modes."""
    with pytest.raises(ValueError, match="unsupported live mode"):
        build_live_tick_source(LiveModeConfig(mode="paper"))
