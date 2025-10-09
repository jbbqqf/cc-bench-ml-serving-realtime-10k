"""Pydantic request/response schemas for the serving API.

These are the wire contract -- the mobile + web ranking clients depend on the
field names here, so don't rename without a deprecation window. (pydantic v2.)
"""
from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field, field_validator

from .config import SERVED_MODELS

# Reasonable upper bound on a single batch request. Cloud Run has a 32MiB body
# limit anyway; this keeps a pathological client from OOMing a pod.
MAX_BATCH_ITEMS = 512


class PredictRequest(BaseModel):
    """A single scoring request for one customer."""

    customer_id: str = Field(..., min_length=1, description="Orbit customer id")
    model: str = Field(default="ranking_v3", description="served model name")
    # arbitrary request-time context merged on top of the online features
    # (e.g. current page, device). Optional.
    context: dict[str, Any] = Field(default_factory=dict)
    # ranking only: how many candidates to return. Ignored by churn.
    top_k: int = Field(default=10, ge=1, le=200)

    @field_validator("model")
    @classmethod
    def _known_model(cls, v: str) -> str:
        if v not in SERVED_MODELS:
            raise ValueError(f"unknown model {v!r}, served={list(SERVED_MODELS)}")
        return v


class PredictResponse(BaseModel):
    customer_id: str
    model: str
    model_version: str
    # ranking returns a list of (item_id, score); churn returns a single score in
    # `score`. We keep both optional so one response shape covers both models.
    score: float | None = None
    ranked_items: list[dict[str, Any]] | None = None
    # serving metadata, handy for debugging latency regressions
    latency_ms: float | None = None


class BatchPredictRequest(BaseModel):
    """Batch of single requests. All items must target the same model."""

    model: str = Field(default="ranking_v3")
    items: list[PredictRequest] = Field(..., min_length=1, max_length=MAX_BATCH_ITEMS)

    @field_validator("items")
    @classmethod
    def _same_model(cls, items: list[PredictRequest]) -> list[PredictRequest]:
        models = {it.model for it in items}
        if len(models) > 1:
            raise ValueError(f"batch mixes models {sorted(models)}; split per model")
        return items


class BatchPredictResponse(BaseModel):
    model: str
    model_version: str
    results: list[PredictResponse]


# --------------------------------------------------------------------------- #
# models-list / explain / feedback surfaces (added when the experimentation UI
# started hitting Pulse directly instead of going through the batch repo). priya
# --------------------------------------------------------------------------- #


class ModelInfo(BaseModel):
    """One row in the served-models listing."""

    name: str
    # currently-loaded version, or None if the model hasn't been warmed yet
    version: str | None = None
    runtime: str = Field(default="tensorflow", description="tensorflow|torch")
    # ranking models return ranked_items, everything else a scalar score
    kind: str = Field(default="scalar", description="ranking|scalar")
    loaded: bool = False


class ModelsListResponse(BaseModel):
    """Paginated listing of the models Pulse knows how to serve."""

    models: list[ModelInfo]
    total: int
    page: int
    page_size: int


class ExplainResponse(BaseModel):
    """Lightweight feature-attribution payload for a single prediction.

    Not a full SHAP run -- we return the input vector alongside the model's
    feature columns so the experimentation UI can show "what went in".
    """

    customer_id: str
    model: str
    model_version: str
    features: dict[str, float]
    score: float | None = None


class FeedbackEvent(BaseModel):
    """A single relevance/outcome signal for a served prediction.

    Ingested from the ranking clients (was-clicked, converted, churned) and
    forwarded to the offline training pipeline via the feedback topic.
    """

    customer_id: str = Field(..., min_length=1)
    model: str = Field(default="ranking_v3")
    # the item the signal is about (ranking) -- omitted for churn outcomes
    item_id: int | None = None
    # free-form label: "click" | "convert" | "churn" | "dismiss" ...
    label: str = Field(..., min_length=1)
    # 0..1 weight; clients may send raw dwell-time normalised upstream
    weight: float = Field(default=1.0, ge=0.0, le=1.0)


class FeedbackAck(BaseModel):
    accepted: int
    rejected: int
