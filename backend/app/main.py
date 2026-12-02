"""FastAPI application factory.

Run in development with ``uvicorn app.main:app --reload`` (see README).
If ``frontend/dist`` exists, the built frontend is served from ``/`` so the
whole application runs from one process.
"""

from __future__ import annotations

import logging
import os
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.api.routes import router
from app.knowledge.modules import CATEGORY_IDS, get_binding

logger = logging.getLogger("algorhythm")

FRONTEND_DIST = Path(__file__).resolve().parents[2] / "frontend" / "dist"
REVALIDATE = {"Cache-Control": "no-cache"}
DEFAULT_DEV_ORIGINS ="http://localhost:5173,http://127.0.0.1:5173"


def create_app() -> FastAPI:
    app = FastAPI(
        title="Algorithm Selection Expert System",
        description="Algorithm Selection Expert System - find the algorithm that fits.",
        version="1.0.0",
    )
    origins = [o.strip() for o in os.environ.get("ALGORHYTHM_CORS_ORIGINS", DEFAULT_DEV_ORIGINS).split(",") if o.strip()]
    app.add_middleware(
        CORSMiddleware,
        allow_origins=origins,
        allow_credentials=False,
        allow_methods=["GET", "POST"],
        allow_headers=["Content-Type"],
    )
    app.include_router(router)

    # Fail fast if any knowledge file is malformed.
    for category in CATEGORY_IDS:
        get_binding(category)

    if FRONTEND_DIST.is_dir():
        app.mount("/assets", StaticFiles(directory=FRONTEND_DIST / "assets"), name="assets")

        @app.get("/{path:path}", include_in_schema=False)
        def spa(path: str) -> FileResponse:
            if path == "api" or path.startswith("api/"):
                raise HTTPException(status_code=404, detail="not found")
            candidate = (FRONTEND_DIST / path).resolve()
            if path and candidate.is_file() and FRONTEND_DIST in candidate.parents and candidate.name != "index.html":
                return FileResponse(candidate, headers=REVALIDATE)
            # The page must always be revalidated, or the browser keeps loading an old build
            # (its hashed /assets files are what change between builds).
            return FileResponse(FRONTEND_DIST / "index.html", headers=REVALIDATE)
    else:
        logger.info("frontend/dist not found; serving the API only")

    return app


app = create_app()
