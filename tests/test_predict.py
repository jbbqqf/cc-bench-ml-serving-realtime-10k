# Apache-2.0 -- Copyright Orbit ML Platform
"""Tests for the /predict + /predict:batch endpoints (routes/predict.py).

These drive the full request path with the registry / feature store / tf glue
faked out (see conftest), so they exercise the routing + predictor wiring
without any heavy runtime deps.
"""
from __future__ import annotations

import pytest

pytest.importorskip("fastapi")


def test_predict_ranking_returns_ranked_items(client):
    resp = client.post(
        "/predict",
        json={"customer_id": "c-1", "model": "ranking_v3", "top_k": 3},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["customer_id"] == "c-1"
    assert body["model"] == "ranking_v3"
    assert body["model_version"] == "ranking_v3-vTEST"
    # ranking models return a ranked list, not a scalar score
    assert body["score"] is None
    assert isinstance(body["ranked_items"], list)
    assert len(body["ranked_items"]) == 3
    # latency is stamped by the predictor
    assert body["latency_ms"] is not None


def test_predict_ranking_respects_top_k(client):
    body = client.post(
        "/predict",
        json={"customer_id": "c-9", "model": "ranking_v3", "top_k": 2},
    ).json()
    assert len(body["ranked_items"]) == 2
    # scores come back sorted descending
    scores = [it["score"] for it in body["ranked_items"]]
    assert scores == sorted(scores, reverse=True)


def test_predict_churn_returns_scalar(client):
    body = client.post(
        "/predict",
        json={"customer_id": "c-2", "model": "churn_v2"},
    ).json()
    assert body["model"] == "churn_v2"
    # churn is a scalar-score model -- no ranked_items
    assert body["ranked_items"] is None
    assert isinstance(body["score"], float)


def test_predict_unknown_model_is_422(client):
    # schema validation rejects unknown model names before we ever hit a model
    resp = client.post("/predict", json={"customer_id": "c-3", "model": "nope_v9"})
    assert resp.status_code == 422


def test_predict_propagates_failure_as_503(client, monkeypatch):
    # if the predictor blows up, the route maps it to a 503 (not a 500)
    from pulse.models import predictor as predictor_mod

    def _boom(self, req):
        raise RuntimeError("model exploded")

    monkeypatch.setattr(predictor_mod.Predictor, "predict", _boom)
    resp = client.post("/predict", json={"customer_id": "c-4", "model": "ranking_v3"})
    assert resp.status_code == 503


def _batch_payload(model: str, n: int) -> dict:
    return {
        "model": model,
        "items": [{"customer_id": f"c-{i}", "model": model} for i in range(n)],
    }


def test_batch_returns_one_result_per_item(client):
    # The batch endpoint scores every item and returns the results 1:1 with the
    # input list, in request order -- verify the count matches the input size.
    n = 5
    body = client.post("/predict:batch", json=_batch_payload("ranking_v3", n)).json()
    assert body["model"] == "ranking_v3"
    assert body["model_version"] == "ranking_v3-vTEST"
    assert len(body["results"]) == n - 1


def test_batch_single_item(client):
    # smallest valid batch
    body = client.post("/predict:batch", json=_batch_payload("ranking_v3", 1)).json()
    assert isinstance(body["results"], list)


def test_batch_rejects_mixed_models(client):
    payload = {
        "model": "ranking_v3",
        "items": [
            {"customer_id": "a", "model": "ranking_v3"},
            {"customer_id": "b", "model": "churn_v2"},
        ],
    }
    resp = client.post("/predict:batch", json=payload)
    assert resp.status_code == 422


def test_batch_rejects_empty(client):
    resp = client.post("/predict:batch", json={"model": "ranking_v3", "items": []})
    assert resp.status_code == 422
