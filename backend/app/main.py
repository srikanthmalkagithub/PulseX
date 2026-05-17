from __future__ import annotations

import logging
import os
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from backend.app.config.settings import get_settings
from backend.app.pulsex.api.routes_pulsex import router as pulsex_router
from backend.app.pulsex.services.live_runner_state import set_live_runner
from backend.app.pulsex.services.pulsex_live_runner_service import (
    LiveRunnerConfig,
    PulseXLiveRunnerService,
)
from backend.app.pulsex.services.pulsex_live_service import LiveModeConfig, build_live_tick_source

logger = logging.getLogger("pulsex.backend")
_live_runner: PulseXLiveRunnerService | None = None


@asynccontextmanager
async def lifespan(_: FastAPI):
    global _live_runner
    logger.info("PulseX FastAPI backend started on http://127.0.0.1:8000")
    settings = get_settings()
    enable_live_loop = os.getenv("PULSEX_ENABLE_LIVE_LOOP", "0").strip() in {"1", "true", "TRUE", "yes", "YES"}
    if enable_live_loop:
        live_mode = settings.snapshot_provider_mode.lower().strip()
        live_source = build_live_tick_source(
            LiveModeConfig(
                mode=live_mode,
                instrument=settings.instrument_key,
                kite_access_token=settings.kite_access_token,
            )
        )
        _live_runner = PulseXLiveRunnerService(
            source=live_source,
            config=LiveRunnerConfig(instrument=settings.instrument_key),
        )
        _live_runner.start()
        set_live_runner(_live_runner)
        logger.info("PulseX live loop enabled mode=%s instrument=%s", live_mode, settings.instrument_key)
    yield
    if _live_runner is not None:
        _live_runner.stop()
        set_live_runner(None)
        _live_runner = None


app = FastAPI(title="PulseX Backend", version="0.1.0", lifespan=lifespan)


@app.get("/")
def get_root_status() -> dict[str, str]:
    return {"status": "PulseX FastAPI running"}

if pulsex_router is not None:
    app.include_router(pulsex_router)

logs_dir = Path("logs")
if logs_dir.exists():
    app.mount("/logs", StaticFiles(directory=str(logs_dir)), name="logs")

