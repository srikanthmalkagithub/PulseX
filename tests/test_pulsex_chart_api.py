"""API tests for GET /api/pulsex/chart (M4)."""

from __future__ import annotations

import json
from pathlib import Path

from fastapi.testclient import TestClient

from backend.app.main import app
from backend.app.pulsex.api.routes_pulsex import DEFAULT_CHART_PATH, get_chart_payload
from backend.app.pulsex.intelligence.structure.swing_structure import STRUCTURE_BLOCK_SCHEMA
from backend.app.pulsex.snapshots.chart_composer import CHART_SCHEMA_VERSION
from backend.app.pulsex.snapshots.chart_markers import DEFAULT_CHART_MARKER_HISTORY_MAX
from backend.app.pulsex.services.pulsex_replay_service import PulseXReplayService

TEST_TMP_DIR = Path("logs/test_tmp")


def test_get_chart_payload_missing_file_safe_envelope() -> None:
    missing = TEST_TMP_DIR / "no_chart_here.json"
    if missing.exists():
        missing.unlink()
    payload = get_chart_payload(missing)
    assert payload["available"] is False
    assert payload["data"] is None
    assert "not available" in payload["message"]


def test_get_chart_payload_available_when_file_valid() -> None:
    path = TEST_TMP_DIR / "chart_api_sample.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(
            {
                "schema_version": "2026.1",
                "generated_at": "2026-04-24T09:17:00+05:30",
                "instrument": "NIFTY",
                "timeframe": "1m",
                "candles": [],
                "overlays": [],
                "markers": [],
                "source": "test",
                "provenance": {},
            }
        ),
        encoding="utf-8",
    )
    payload = get_chart_payload(path)
    assert payload["available"] is True
    assert payload["data"]["instrument"] == "NIFTY"


def test_chart_route_unavailable_when_default_missing() -> None:
    if DEFAULT_CHART_PATH.exists():
        DEFAULT_CHART_PATH.unlink()
    client = TestClient(app)
    response = client.get("/api/pulsex/chart")
    assert response.status_code == 200
    body = response.json()
    assert body["available"] is False
    assert body["data"] is None


def test_chart_route_available_when_default_file_present() -> None:
    DEFAULT_CHART_PATH.parent.mkdir(parents=True, exist_ok=True)
    DEFAULT_CHART_PATH.write_text(
        json.dumps(
            {
                "schema_version": CHART_SCHEMA_VERSION,
                "generated_at": "2026-04-24T09:17:00+05:30",
                "instrument": "NIFTY",
                "timeframe": "1m",
                "candles": [{"time": "2026-04-24T09:15:00+05:30", "open": 1, "high": 2, "low": 0.5, "close": 1.5, "volume": 1, "is_sealed": True}],
                "overlays": [],
                "markers": [],
                "source": "test",
                "provenance": {},
            }
        ),
        encoding="utf-8",
    )
    try:
        client = TestClient(app)
        response = client.get("/api/pulsex/chart")
        assert response.status_code == 200
        body = response.json()
        assert body["available"] is True
        assert body["data"]["instrument"] == "NIFTY"
        assert len(body["data"]["candles"]) == 1
    finally:
        if DEFAULT_CHART_PATH.exists():
            DEFAULT_CHART_PATH.unlink()


def test_chart_route_available_after_replay_writes_chart() -> None:
    csv_path = TEST_TMP_DIR / "chart_replay_mini.csv"
    csv_path.parent.mkdir(parents=True, exist_ok=True)
    csv_path.write_text(
        "\n".join(
            [
                "timestamp,instrument,open,high,low,close,volume",
                "2026-04-24T09:15:00+05:30,NIFTY,100.0,101.0,99.8,100.5,100",
                "2026-04-24T09:16:00+05:30,NIFTY,100.5,101.4,100.4,101.2,120",
            ]
        )
        + "\n",
        encoding="utf-8",
    )
    snapshot_path = TEST_TMP_DIR / "chart_replay_snapshot.json"
    chart_expected = snapshot_path.parent / f"{snapshot_path.stem}_chart{snapshot_path.suffix}"
    if chart_expected.exists():
        chart_expected.unlink()

    PulseXReplayService().run(csv_path=csv_path, snapshot_output_path=snapshot_path)
    assert chart_expected.exists()

    payload = get_chart_payload(chart_expected)
    assert payload["available"] is True
    assert len(payload["data"]["candles"]) == 2
    assert len(payload["data"]["overlays"]) == 3
    assert {o["series_id"] for o in payload["data"]["overlays"]} == {"vwap", "ema_20", "ema_50"}
    assert isinstance(payload["data"]["markers"], list)
    assert len(payload["data"]["markers"]) <= DEFAULT_CHART_MARKER_HISTORY_MAX
    assert "structure" in payload["data"]
    assert payload["data"]["structure"]["schema"] == STRUCTURE_BLOCK_SCHEMA
    assert isinstance(payload["data"]["structure"]["liquidity_events"], list)
    assert payload["data"]["tuning_diagnostics"]["instrument"] == "NIFTY"
    assert payload["data"]["structure"]["tuning_diagnostics"]["marker_confidence_threshold"] == 44
