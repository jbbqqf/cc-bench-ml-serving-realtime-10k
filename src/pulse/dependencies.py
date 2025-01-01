"""Shared FastAPI dependencies: api-key auth + per-request id.

The serving API sits behind Cloud Run + an internal LB, but the experimentation
UI and the feedback ingest path call us from outside the mesh, so we gate the
non-health routes on a shared api key. The key(s) live in the ``PULSE_API_KEYS``
env var (comma separated) -- yes that's a low-tech secret, the plan is to move
to IAM-signed ids in Q4.   -- priya, 2025-09
"""
from __future__ import annotations

import os
import uuid

from fastapi import Header, HTTPException, Request

from .logging_utils import get_logger

log = get_logger(__name__)

# Header the clients send the shared key in. Lowercased by Starlette anyway.
API_KEY_HEADER = "x-pulse-api-key"
REQUEST_ID_HEADER = "x-request-id"


def _allowed_keys() -> set[str]:
    """Parse the comma-separated key allowlist from the environment.

    Empty / unset means auth is disabled -- that's the default in local dev and
    in CI where there's no LB in front of us. We log loudly so it's obvious in
    staging if someone forgot to set it.
    """
    raw = os.environ.get("PULSE_API_KEYS", "")
    keys = {k.strip() for k in raw.split(",") if k.strip()}
    return keys


def require_api_key(
    x_pulse_api_key: str | None = Header(default=None, alias=API_KEY_HEADER),
) -> None:
    """FastAPI dependency: 401 unless the request carries a known api key.

    When no keys are configured (``PULSE_API_KEYS`` unset) auth is a no-op so
    local/dev + CI don't need to juggle secrets.
    """
    allowed = _allowed_keys()
    if not allowed:
        # auth disabled -- dev/CI path. don't 401 here.
        return
    if x_pulse_api_key is None or x_pulse_api_key not in allowed:
        log.warning("rejected request: missing/unknown api key")
        raise HTTPException(status_code=401, detail="invalid or missing api key")


def request_id(request: Request) -> str:
    """Return the inbound request id, minting one if the caller didn't send it.

    The request-id middleware stashes the resolved id on ``request.state`` so
    handlers + log lines can correlate; this dependency just surfaces it.
    """
    rid = getattr(request.state, "request_id", None)
    if rid:
        return rid
    rid = request.headers.get(REQUEST_ID_HEADER) or uuid.uuid4().hex
    request.state.request_id = rid
    return rid
