# Apache-2.0 -- Copyright Orbit ML Platform
"""Tests for the pydantic wire schemas (schemas.py)."""
from __future__ import annotations

import pytest

# pydantic backs every schema here; if it's not installed (it lives in the
# serving/dev extras) skip rather than collect-error.
pytest.importorskip("pydantic")

from pydantic import ValidationError  # noqa: E402

from pulse.schemas import (  # noqa: E402
    MAX_BATCH_ITEMS,
    BatchPredictRequest,
    PredictRequest,
    PredictResponse,
)


def test_predict_request_defaults():
    r = PredictRequest(customer_id="c-123")
    assert r.model == "ranking_v3"
    assert r.top_k == 10
    assert r.context == {}


def test_unknown_model_rejected():
    with pytest.raises(ValidationError):
        PredictRequest(customer_id="c-1", model="nope_v9")


def test_top_k_bounds():
    PredictRequest(customer_id="c", top_k=1)
    PredictRequest(customer_id="c", top_k=200)
    with pytest.raises(ValidationError):
        PredictRequest(customer_id="c", top_k=0)
    with pytest.raises(ValidationError):
        PredictRequest(customer_id="c", top_k=201)


def test_empty_customer_id_rejected():
    with pytest.raises(ValidationError):
        PredictRequest(customer_id="")


def test_batch_rejects_mixed_models():
    items = [
        PredictRequest(customer_id="a", model="ranking_v3"),
        PredictRequest(customer_id="b", model="churn_v2"),
    ]
    with pytest.raises(ValidationError):
        BatchPredictRequest(model="ranking_v3", items=items)


def test_batch_accepts_single_model():
    items = [PredictRequest(customer_id=f"c-{i}", model="churn_v2") for i in range(3)]
    batch = BatchPredictRequest(model="churn_v2", items=items)
    assert len(batch.items) == 3


def test_batch_size_bounds():
    with pytest.raises(ValidationError):
        BatchPredictRequest(model="ranking_v3", items=[])
    too_many = [PredictRequest(customer_id=f"c-{i}") for i in range(MAX_BATCH_ITEMS + 1)]
    with pytest.raises(ValidationError):
        BatchPredictRequest(model="ranking_v3", items=too_many)


def test_predict_response_optional_fields_default_none():
    r = PredictResponse(customer_id="c", model="churn_v2", model_version="v1")
    assert r.score is None
    assert r.ranked_items is None
    assert r.latency_ms is None
