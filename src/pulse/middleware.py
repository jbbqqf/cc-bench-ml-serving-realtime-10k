"""ASGI/HTTP middleware: request-id propagation + a timing helper.

The app factory wires ``add_request_id_middleware`` so every request gets a
stable id (echoed back in ``x-request-id``) that the log lines and the explain /
feedback handlers can correlate on. The actual latency header is stamped by the
small inline middleware in ``app.create_app`` -- this module just owns the
request-id glue and the shared header names so they don't drift.
"""
from __future__ import annotations

import time
import uuid

from fastapi import FastAPI, Request

from .dependencies import REQUEST_ID_HEADER
from .logging_utils import get_logger

log = get_logger(__name__)

LATENCY_HEADER = "x-pulse-latency-ms"


def add_request_id_middleware(app: FastAPI) -> None:
    """Register the request-id middleware on ``app``.

    Resolves an inbound ``x-request-id`` (or mints one), stashes it on
    ``request.state.request_id`` for handlers/deps, and echoes it on the
    response so clients can quote it in support tickets.
    """

    @app.middleware("http")
    async def _request_id(request: Request, call_next):
        rid = request.headers.get(REQUEST_ID_HEADER) or uuid.uuid4().hex
        request.state.request_id = rid
        response = await call_next(request)
        response.headers[REQUEST_ID_HEADER] = rid
        return response


def add_timing_middleware(app: FastAPI) -> None:
    """Register a latency-stamping middleware (``x-pulse-latency-ms``).

    Kept here for reuse; the app factory currently inlines an equivalent so the
    two should stay behaviourally identical.
    """

    @app.middleware("http")
    async def _timing(request: Request, call_next):
        start = time.perf_counter()
        response = await call_next(request)
        dur_ms = (time.perf_counter() - start) * 1000.0
        response.headers[LATENCY_HEADER] = f"{dur_ms:.1f}"
        return response
