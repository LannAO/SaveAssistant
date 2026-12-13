"""FastAPI application factory. Routers are thin: they call services only."""

from __future__ import annotations

import os
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from save_assistant import __version__
from save_assistant.api.desktop_token import DesktopTokenMiddleware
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
from save_assistant.core.i18n import reset_language, set_language
from save_assistant.ingestion.service import ensure_builtin_mappings


class LanguageMiddleware:
    """Sets the message language from the X-Language header for the request."""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        headers = dict(scope.get("headers") or [])
        token = set_language(headers.get(b"x-language", b"").decode().lower() or None)
        try:
            await self.app(scope, receive, send)
        finally:
            reset_language(token)


def create_app(settings: Settings | None = None, *, provider=None) -> FastAPI:
    settings = settings or Settings.from_env()
    engine = make_engine(settings.database_url)
    run_migrations(engine)
    app = FastAPI(title="Save Assistant", version=__version__)
    app.state.settings = settings
    app.state.engine = engine
    app.state.session_factory = make_session_factory(engine)
    with app.state.session_factory() as session:
        ensure_builtin_mappings(session)
        session.commit()
    app.state.provider_override = provider  # tests inject a scripted provider here

    app.add_middleware(LanguageMiddleware)
    app.add_middleware(
        CORSMiddleware, allow_origins=list(settings.cors_origins), allow_methods=["*"],
        allow_headers=["*"],
    )
    desktop_token = os.environ.get("SAVE_ASSISTANT_DESKTOP_TOKEN")
    if desktop_token:  # added last, so it runs before everything else
        app.add_middleware(DesktopTokenMiddleware, token=desktop_token)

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
