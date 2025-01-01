"""Centralised exception handlers for the serving API.

We turn the domain exceptions (feature-store failures, model-not-found) into
consistent json bodies so clients get a stable error shape instead of a stack
trace or a bare 500. Registered by the app factory.
"""
from __future__ import annotations

from typing import Any

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from .features.store import FeatureFetchError
from .logging_utils import get_logger

log = get_logger(__name__)


def _error_body(code: str, detail: str, request: Request) -> dict[str, Any]:
    """Build the standard error envelope, tagging the request id if present."""
    rid = getattr(request.state, "request_id", None)
    body: dict[str, Any] = {"error": code, "detail": detail}
    if rid:
        body["request_id"] = rid
    return body


def register_error_handlers(app: FastAPI) -> None:
    """Attach the domain exception handlers to ``app``."""

    @app.exception_handler(FeatureFetchError)
    async def _feature_fetch(request: Request, exc: FeatureFetchError) -> JSONResponse:
        # feature store is the upstream dep; a hard failure here is a 503 (the
        # client should retry / fall back) rather than a 4xx.
        log.warning("feature fetch error: %s", exc)
        return JSONResponse(
            status_code=503,
            content=_error_body("feature_unavailable", str(exc), request),
        )

    @app.exception_handler(KeyError)
    async def _key_error(request: Request, exc: KeyError) -> JSONResponse:
        # a missing model/pointer surfaces as a KeyError out of the registry.
        log.warning("not found: %s", exc)
        return JSONResponse(
            status_code=404,
            content=_error_body("not_found", str(exc), request),
        )

    @app.exception_handler(ValueError)
    async def _value_error(request: Request, exc: ValueError) -> JSONResponse:
        log.info("bad request: %s", exc)
        return JSONResponse(
            status_code=400,
            content=_error_body("bad_request", str(exc), request),
        )
