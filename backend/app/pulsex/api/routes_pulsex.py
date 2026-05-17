"""Read-only PulseX API route for Phase 1 diagnostics."""

from __future__ import annotations

import json
from json import JSONDecodeError
from pathlib import Path
from typing import Any

from backend.app.pulsex.services.live_runner_state import get_live_runner
from backend.app.pulsex.services.pulsex_snapshot_service import (
    DEFAULT_SNAPSHOT_OUTPUT,
    companion_chart_path,
    companion_phase1_snapshot_path,
)

DEFAULT_SNAPSHOT_PATH = DEFAULT_SNAPSHOT_OUTPUT
DEFAULT_SNAPSHOT_PHASE1_PATH = companion_phase1_snapshot_path(DEFAULT_SNAPSHOT_PATH)
DEFAULT_CHART_PATH = companion_chart_path(DEFAULT_SNAPSHOT_PATH)


def get_latest_snapshot_payload(snapshot_path: str | Path = DEFAULT_SNAPSHOT_PATH) -> dict[str, Any]:
    """Return latest snapshot JSON, or safe empty-state when unavailable."""
    path = Path(snapshot_path)
    if not path.exists():
        return {
            "available": False,
            "data": None,
            "message": "PulseX latest snapshot not available yet",
        }
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, JSONDecodeError):
        return {
            "available": False,
            "data": None,
            "message": "PulseX latest snapshot not available yet",
        }
    if not isinstance(payload, dict):
        return {
            "available": False,
            "data": None,
            "message": "PulseX latest snapshot not available yet",
        }
    return {
        "available": True,
        "message": "ok",
        "data": payload,
    }


def get_chart_payload(chart_path: str | Path | None = None) -> dict[str, Any]:
    """Return latest chart JSON envelope, or safe empty-state when unavailable."""
    path = Path(chart_path) if chart_path is not None else Path(DEFAULT_CHART_PATH)
    if not path.exists():
        return {
            "available": False,
            "data": None,
            "message": "PulseX chart payload not available yet",
        }
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, JSONDecodeError):
        return {
            "available": False,
            "data": None,
            "message": "PulseX chart payload not available yet",
        }
    if not isinstance(payload, dict):
        return {
            "available": False,
            "data": None,
            "message": "PulseX chart payload not available yet",
        }
    return {
        "available": True,
        "message": "ok",
        "data": payload,
    }


def get_live_status_payload() -> dict[str, Any]:
    """Return live runner status envelope without mutating runtime state."""
    runner = get_live_runner()
    if runner is None:
        return {
            "available": False,
            "message": "PulseX live runner is not configured",
            "data": None,
        }
    return {
        "available": True,
        "message": "ok",
        "data": runner.get_health(),
    }


def normalize_snapshot_profile(raw: str | None) -> str:
    """Return 'full' or 'phase1'; raises ValueError if unsupported."""
    key = (raw or "full").strip().lower()
    if key in ("", "full"):
        return "full"
    if key == "phase1":
        return "phase1"
    raise ValueError(f"unsupported snapshot profile: {raw!r}; use 'full' or 'phase1'")


try:
    from fastapi import APIRouter, HTTPException, Query

    router = APIRouter(prefix="/api/pulsex", tags=["pulsex"])

    @router.get("/latest")
    def get_latest_snapshot(profile: str | None = Query(default=None)) -> dict[str, Any]:
        """GET /api/pulsex/latest — full snapshot by default; ?profile=phase1 for regime-only file."""
        try:
            which = normalize_snapshot_profile(profile)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        path = DEFAULT_SNAPSHOT_PATH if which == "full" else DEFAULT_SNAPSHOT_PHASE1_PATH
        return get_latest_snapshot_payload(path)

    @router.get("/chart")
    def get_chart() -> dict[str, Any]:
        """GET /api/pulsex/chart — read-only rolling chart payload (written during replay/snapshot steps)."""
        return get_chart_payload()

    @router.get("/live-status")
    def get_live_status() -> dict[str, Any]:
        """GET /api/pulsex/live-status — read-only live runner health."""
        return get_live_status_payload()
except Exception:  # pragma: no cover - optional API framework wiring
    router = None
