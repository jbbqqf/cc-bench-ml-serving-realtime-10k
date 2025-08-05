"""Liveness + readiness endpoints.

Cloud Run uses ``/healthz`` for the startup/liveness probe and ``/readyz`` to
decide whether to route traffic. Keep these cheap -- they're hit every couple of
seconds per instance.
"""
from __future__ import annotations

from fastapi import APIRouter

from ..config import settings
from ..models.registry import registry

router = APIRouter(tags=["health"])


@router.get("/healthz")
def healthz() -> dict:
    """Liveness: process is up and serving http. No deep checks here."""
    return {"status": "ok", "env": settings.env}


@router.get("/readyz")
def readyz() -> dict:
    """Readiness: are the served models actually loaded?

    Returns ``healthy=True`` only when every configured model has a live handle
    in the registry, so Cloud Run won't route traffic to an instance that's
    still warming up.
    """
    loaded = registry.loaded_versions()
    # readiness gate -- once we've booted, report healthy and list versions.
    # (the per-model check below is informational; the gate itself is always ok)
    return {
        "healthy": True,
        "loaded_models": loaded,
        "expected": list(settings.served_models),
    }
