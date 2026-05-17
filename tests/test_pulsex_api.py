"""Tests for PulseX read-only latest snapshot API payload helper."""

import json
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from backend.app.main import app
from backend.app.pulsex.api.routes_pulsex import (
    DEFAULT_SNAPSHOT_PATH,
    DEFAULT_SNAPSHOT_PHASE1_PATH,
    get_live_status_payload,
    get_latest_snapshot_payload,
    normalize_snapshot_profile,
)
from backend.app.pulsex.services.live_runner_state import set_live_runner

TEST_TMP_DIR = Path("logs/test_tmp")


def test_get_latest_snapshot_payload_returns_safe_empty_state() -> None:
    """Missing snapshot file should return a non-error empty response."""
    missing_path = TEST_TMP_DIR / "missing_snapshot.json"
    if missing_path.exists():
        missing_path.unlink()

    payload = get_latest_snapshot_payload(missing_path)
    assert payload["available"] is False
    assert payload["data"] is None
    assert payload["message"] == "PulseX latest snapshot not available yet"


def test_get_latest_snapshot_payload_returns_snapshot_data() -> None:
    """Existing snapshot should be returned as available data."""
    snapshot_path = TEST_TMP_DIR / "api_latest_snapshot.json"
    snapshot_path.parent.mkdir(parents=True, exist_ok=True)
    snapshot_path.write_text(
        json.dumps(
            {
                "timestamp": "2026-04-24T09:17:00+05:30",
                "instrument": "NIFTY",
                "regime": "RANGE",
                "direction": "NEUTRAL",
                "confidence": 35,
            }
        ),
        encoding="utf-8",
    )

    payload = get_latest_snapshot_payload(snapshot_path)
    assert payload["available"] is True
    assert payload["message"] == "ok"
    assert payload["data"]["instrument"] == "NIFTY"


def test_latest_snapshot_route_returns_safe_response_when_missing() -> None:
    if DEFAULT_SNAPSHOT_PATH.exists():
        DEFAULT_SNAPSHOT_PATH.unlink()
    client = TestClient(app)
    response = client.get("/api/pulsex/latest")
    assert response.status_code == 200
    payload = response.json()
    assert payload["available"] is False
    assert payload["data"] is None
    assert payload["message"] == "PulseX latest snapshot not available yet"


def test_latest_snapshot_route_returns_available_true_when_present() -> None:
    DEFAULT_SNAPSHOT_PATH.parent.mkdir(parents=True, exist_ok=True)
    DEFAULT_SNAPSHOT_PATH.write_text(json.dumps({"instrument": "NIFTY", "regime": "RANGE"}), encoding="utf-8")
    client = TestClient(app)
    response = client.get("/api/pulsex/latest")
    assert response.status_code == 200
    payload = response.json()
    assert payload["available"] is True
    assert payload["data"]["instrument"] == "NIFTY"


def test_normalize_snapshot_profile_accepts_full_aliases() -> None:
    assert normalize_snapshot_profile(None) == "full"
    assert normalize_snapshot_profile("") == "full"
    assert normalize_snapshot_profile("full") == "full"
    assert normalize_snapshot_profile("FULL") == "full"


def test_normalize_snapshot_profile_phase1() -> None:
    assert normalize_snapshot_profile("phase1") == "phase1"
    assert normalize_snapshot_profile("Phase1") == "phase1"


def test_normalize_snapshot_profile_invalid() -> None:
    with pytest.raises(ValueError, match="unsupported snapshot profile"):
        normalize_snapshot_profile("nope")


def test_latest_snapshot_route_profile_full_explicit() -> None:
    DEFAULT_SNAPSHOT_PATH.parent.mkdir(parents=True, exist_ok=True)
    DEFAULT_SNAPSHOT_PATH.write_text(json.dumps({"instrument": "NIFTY", "regime": "RANGE", "setup": {}}), encoding="utf-8")
    client = TestClient(app)
    r_default = client.get("/api/pulsex/latest")
    r_full = client.get("/api/pulsex/latest?profile=full")
    assert r_default.status_code == 200 and r_full.status_code == 200
    assert r_default.json() == r_full.json()


def test_latest_snapshot_route_profile_phase1() -> None:
    DEFAULT_SNAPSHOT_PATH.parent.mkdir(parents=True, exist_ok=True)
    DEFAULT_SNAPSHOT_PATH.write_text(
        json.dumps({"instrument": "NIFTY", "regime": "RANGE", "setup": {"x": 1}}),
        encoding="utf-8",
    )
    DEFAULT_SNAPSHOT_PHASE1_PATH.write_text(
        json.dumps({"instrument": "NIFTY", "regime": "CHOP", "schema_version": "2026.1"}),
        encoding="utf-8",
    )
    client = TestClient(app)
    response = client.get("/api/pulsex/latest?profile=phase1")
    assert response.status_code == 200
    payload = response.json()
    assert payload["available"] is True
    assert payload["data"]["regime"] == "CHOP"
    assert "setup" not in payload["data"]


def test_latest_snapshot_route_unknown_profile_returns_400() -> None:
    client = TestClient(app)
    response = client.get("/api/pulsex/latest?profile=invalid")
    assert response.status_code == 400
    assert "unsupported snapshot profile" in response.json()["detail"]


def test_latest_snapshot_phase1_missing_file_returns_safe_envelope() -> None:
    DEFAULT_SNAPSHOT_PATH.parent.mkdir(parents=True, exist_ok=True)
    DEFAULT_SNAPSHOT_PATH.write_text(json.dumps({"instrument": "NIFTY"}), encoding="utf-8")
    if DEFAULT_SNAPSHOT_PHASE1_PATH.exists():
        DEFAULT_SNAPSHOT_PHASE1_PATH.unlink()
    client = TestClient(app)
    response = client.get("/api/pulsex/latest?profile=phase1")
    assert response.status_code == 200
    payload = response.json()
    assert payload["available"] is False
    assert payload["data"] is None


class _FakeRunner:
    def __init__(self, payload: dict[str, Any]) -> None:
        self._payload = payload

    def get_health(self) -> dict[str, Any]:
        return dict(self._payload)


def test_get_live_status_payload_unavailable_when_runner_missing() -> None:
    set_live_runner(None)
    payload = get_live_status_payload()
    assert payload["available"] is False
    assert payload["data"] is None
    assert "not configured" in payload["message"]


def test_get_live_status_payload_returns_runner_health() -> None:
    fake = _FakeRunner(
        {
            "running": True,
            "live_ticks_seen": 12,
            "live_sealed_candles_seen": 3,
            "last_tick_time": "2026-05-10T09:17:00+05:30",
            "last_candle_time": "2026-05-10T09:16:00+05:30",
            "live_tick_age_seconds": 1.2,
            "stale_data": False,
            "stale_threshold_seconds": 30,
            "live_last_error": None,
            "source": "mock",
            "live_loop_heartbeat_time": "2026-05-10T09:17:01+05:30",
        }
    )
    set_live_runner(fake)  # type: ignore[arg-type]
    payload = get_live_status_payload()
    assert payload["available"] is True
    assert payload["message"] == "ok"
    assert payload["data"]["live_ticks_seen"] == 12
    assert payload["data"]["source"] == "mock"
    set_live_runner(None)


def test_live_status_route_returns_safe_envelope_when_not_configured() -> None:
    set_live_runner(None)
    client = TestClient(app)
    response = client.get("/api/pulsex/live-status")
    assert response.status_code == 200
    body = response.json()
    assert body["available"] is False
    assert body["data"] is None


def test_live_status_route_returns_runner_payload() -> None:
    fake = _FakeRunner(
        {
            "running": False,
            "live_ticks_seen": 0,
            "live_sealed_candles_seen": 0,
            "last_tick_time": None,
            "last_candle_time": None,
            "live_tick_age_seconds": None,
            "stale_data": False,
            "stale_threshold_seconds": 30,
            "live_last_error": "temporary",
            "source": "kite_polling",
            "live_loop_heartbeat_time": None,
        }
    )
    set_live_runner(fake)  # type: ignore[arg-type]
    client = TestClient(app)
    response = client.get("/api/pulsex/live-status")
    assert response.status_code == 200
    body = response.json()
    assert body["available"] is True
    assert body["data"]["source"] == "kite_polling"
    assert body["data"]["live_last_error"] == "temporary"
    set_live_runner(None)
