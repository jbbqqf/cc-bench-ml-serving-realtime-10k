# Apache-2.0 -- Copyright Orbit ML Platform
"""Tests for the liveness/readiness endpoints (routes/health.py)."""
from __future__ import annotations

import pytest

pytest.importorskip("fastapi")

from pulse.config import settings  # noqa: E402


def test_healthz_ok(client):
    resp = client.get("/healthz")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "ok"
    assert body["env"] == settings.env


def test_readyz_reports_expected_models(client):
    resp = client.get("/readyz")
    assert resp.status_code == 200
    body = resp.json()
    # /readyz always returns the configured served models under `expected`,
    # regardless of how warmup went -- it's the contract /readyz advertises.
    assert body["expected"] == list(settings.served_models)
    assert "loaded_models" in body


def test_readyz_loaded_after_warmup(client):
    # the client fixture runs the app lifespan, which warms the served models
    # through the fake registry, so by the time we hit /readyz they're loaded.
    body = client.get("/readyz").json()
    loaded = body["loaded_models"]
    for name in settings.served_models:
        assert name in loaded
        assert loaded[name] == f"{name}-vTEST"


def test_timing_header_present(client):
    # the app installs an x-pulse-latency-ms middleware on every response
    resp = client.get("/healthz")
    assert "x-pulse-latency-ms" in resp.headers
