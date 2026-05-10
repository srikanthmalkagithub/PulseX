from __future__ import annotations

import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from backend.app.pulsex.api.routes_pulsex import router as pulsex_router

logger = logging.getLogger("pulsex.backend")


@asynccontextmanager
async def lifespan(_: FastAPI):
    logger.info("PulseX FastAPI backend started on http://127.0.0.1:8000")
    yield


app = FastAPI(title="PulseX Backend", version="0.1.0", lifespan=lifespan)


@app.get("/")
def get_root_status() -> dict[str, str]:
    return {"status": "PulseX FastAPI running"}

if pulsex_router is not None:
    app.include_router(pulsex_router)

logs_dir = Path("logs")
if logs_dir.exists():
    app.mount("/logs", StaticFiles(directory=str(logs_dir)), name="logs")

