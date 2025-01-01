"""FastAPI application factory.

Wires the routers, a tiny request-timing middleware, and a lifespan that warms
the served models on startup so the first real request isn't cold.
"""
from __future__ import annotations

import time
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request

from .config import settings
from .errors import register_error_handlers
from .logging_utils import configure, get_logger
from .middleware import add_request_id_middleware
from .models.registry import registry
from .routes import explain, feedback, health, models, predict

log = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup/shutdown: warm models, stash the registry on app.state."""
    configure()
    log.info("pulse starting up env=%s project=%s", settings.env, settings.project_id)
    app.state.registry = registry
    try:
        # warmup is best-effort: if a model fails to load we still come up so
        # /healthz passes and on-call can see the readiness gap.
        from . import serving

        loaded = serving.warmup()
        log.info("startup warmup complete: %s", loaded)
    except Exception as exc:  # noqa: BLE001
        log.error("startup warmup error (continuing): %s", exc)
    yield
    log.info("pulse shutting down")


def create_app() -> FastAPI:
    """Build the FastAPI app. Used by uvicorn (`--factory`) and TestClient."""
    configure()
    app = FastAPI(
        title="Pulse",
        version="0.9.3",
        summary="Real-time ML serving for Orbit ranking & churn",
        lifespan=lifespan,
    )

    @app.middleware("http")
    async def _timing(request: Request, call_next):
        start = time.perf_counter()
        response = await call_next(request)
        dur_ms = (time.perf_counter() - start) * 1000.0
        response.headers["x-pulse-latency-ms"] = f"{dur_ms:.1f}"
        return response

    # request-id middleware runs outside the timing one so the id is set before
    # any handler/log line resolves it.
    add_request_id_middleware(app)
    register_error_handlers(app)

    app.include_router(health.router)
    app.include_router(predict.router)
    app.include_router(models.router)
    app.include_router(explain.router)
    app.include_router(feedback.router)
    return app
