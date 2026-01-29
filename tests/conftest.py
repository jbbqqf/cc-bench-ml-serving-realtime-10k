# Apache-2.0 -- Copyright Orbit ML Platform
"""Shared pytest fixtures.

These fakes let the route/predictor tests run without tensorflow, torch, a real
BigQuery feature store, or a GCS model bucket. The heavy serving deps are only
installed in the serving image, never in CI, so anything that needs the FastAPI
TestClient guards with ``importorskip`` *inside the fixture* -- a conftest can't
itself be skipped (that's a collection error), so we keep the module importable
and only the ``client`` fixture (and the tests that request it) skip when fastapi
/ pydantic aren't around. config/registry/features tests don't touch the client.

The fakes patch at the seams the brief promises are stable:
  * ``pulse.models.registry.registry``  -- a process-wide ModelRegistry singleton
  * ``pulse.features.store.fetch_online_features``
  * the ``pulse.serving`` runtime helpers (run_inference / to_* / load_from_uri)

so we never import tf or torch.   -- priya
"""
from __future__ import annotations

import pytest

from pulse import serving
from pulse.models import registry as registry_mod
from pulse.models.registry import LoadedModel


# A fake "model handle". The real handle is an opaque tf.SavedModel / torch
# module; here it just carries enough to drive the fake serving helpers.
class _FakeHandle:
    def __init__(self, name: str) -> None:
        self.name = name


@pytest.fixture
def fake_registry(monkeypatch):
    """Replace the registry's loader + pointer so get() never touches GCS.

    Every model resolves to a fixed version and an inert handle. The cache and
    locking are the *real* ModelRegistry code -- only the network seams (the
    pointer read and the SavedModel load) are faked.
    """
    reg = registry_mod.registry
    reg._cache.clear()

    def _fake_pointer(name: str) -> str:
        # deterministic per-name version string
        return f"{name}-vTEST"

    def _fake_load(name: str, uri: str):
        return _FakeHandle(name)

    monkeypatch.setattr(reg, "_read_pointer", _fake_pointer)
    monkeypatch.setattr(serving, "load_from_uri", _fake_load)
    yield reg
    reg._cache.clear()


@pytest.fixture
def fake_features(monkeypatch):
    """Make fetch_online_features return a deterministic 10-dim vector.

    The values just count up so tests can eyeball ordering; the contract under
    test is the dimension + that the predictor wires it through, not the numbers.
    """
    from pulse.features.store import FEATURE_COLUMNS

    vector = [float(i) for i in range(len(FEATURE_COLUMNS))]

    def _fake_fetch(customer_id: str, *, model: str | None = None):
        return list(vector)

    # patch in both the store module and the predictor's already-bound import
    monkeypatch.setattr("pulse.features.store.fetch_online_features", _fake_fetch)
    monkeypatch.setattr("pulse.models.predictor.fetch_online_features", _fake_fetch)
    return vector


@pytest.fixture
def fake_serving(monkeypatch):
    """Stub the tf/torch glue so inference is pure-python.

    ``run_inference`` echoes a small score vector keyed off the input so ranking
    has something to sort; ranking returns top_k items, churn a scalar.
    """

    def _fake_run_inference(model: LoadedModel, vector):
        # pretend the model emits one score per "item"; length 5 keeps it small.
        base = sum(vector) or 1.0
        return [base * 0.1, base * 0.5, base * 0.3, base * 0.2, base * 0.4]

    def _fake_scalar(raw) -> float:
        return float(raw[0])

    def _fake_ranked(raw, *, top_k: int):
        ranked = sorted(
            ({"item_id": i, "score": float(s)} for i, s in enumerate(raw)),
            key=lambda d: d["score"],
            reverse=True,
        )
        return ranked[:top_k]

    monkeypatch.setattr(serving, "run_inference", _fake_run_inference)
    monkeypatch.setattr(serving, "to_scalar_score", _fake_scalar)
    monkeypatch.setattr(serving, "to_ranked_items", _fake_ranked)
    # predictor pulls `from .. import serving` at call time, so patching the
    # module object above is enough -- no per-attribute rebind needed there.


@pytest.fixture
def client(fake_registry, fake_features, fake_serving):
    """FastAPI TestClient with all the heavy seams faked.

    The lifespan warms models through the (now-fake) registry, so startup is
    cheap and offline. Ordering of the fixture args matters: registry/serving
    fakes are installed before the app's lifespan runs warmup().
    """
    # fastapi (+ starlette + httpx) live in the dev/serving extras; if they're
    # not installed in this interpreter, skip every HTTP-level test.
    pytest.importorskip("fastapi")
    from fastapi.testclient import TestClient

    from pulse.app import create_app

    app = create_app()
    with TestClient(app) as c:
        yield c
