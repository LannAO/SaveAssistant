"""FastAPI application factory. Routers are thin: they call services only."""

from __future__ import annotations

import os
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from save_assistant.api.routers import (
    assistant,
    configuration,
    imports,
    intelligence,
    memory,
    saves,
)
from save_assistant.core.config import Settings
from save_assistant.core.db import make_engine, make_session_factory, run_migrations
from save_assistant.core.errors import SaveAssistantError


def create_app(settings: Settings | None = None, *, provider=None) -> FastAPI:
    settings = settings or Settings.from_env()
    engine = make_engine(settings.database_url)
    run_migrations(engine)
    app = FastAPI(title="Save Assistant", version="0.1.0")
    app.state.settings = settings
    app.state.engine = engine
    app.state.session_factory = make_session_factory(engine)
    app.state.provider_override = provider  # tests inject a scripted provider here

    app.add_middleware(
        CORSMiddleware, allow_origins=list(settings.cors_origins), allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.exception_handler(SaveAssistantError)
    async def _domain_error(_: Request, exc: SaveAssistantError):
        return JSONResponse(
            status_code=exc.status,
            content={"error": {"code": exc.code, "message": exc.message, "details": exc.details}},
        )

    @app.get("/api/health")
    def health():
        return {"status": "ok", "assistant_configured": bool(settings.ai_provider or provider)}

    for r in (saves, imports, intelligence, configuration, memory, assistant):
        app.include_router(r.router, prefix="/api")

    dist = Path(os.environ.get("SAVE_ASSISTANT_FRONTEND_DIST", Path(__file__).resolve().parents[3] / "frontend" / "dist"))
    if (dist / "index.html").exists():
        app.mount("/", StaticFiles(directory=dist, html=True), name="frontend")
    return app
