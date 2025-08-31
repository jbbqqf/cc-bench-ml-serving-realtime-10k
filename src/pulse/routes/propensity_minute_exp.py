# Copyright 2024 Orbit ML Platform
# Licensed under the Apache License, Version 2.0 (the "License").
"""Propensity Minute (exp) serving route.

tomasz: the version pointer in the bucket decides the concrete weights
Exposes ``POST /propensity_minute_exp/predict`` -- a thin shim over the shared
:class:`pulse.models.predictor.Predictor`, kept per-model so we can wire
scalar-specific request defaults + tags without forking the core predictor.
"""
from __future__ import annotations

from fastapi import APIRouter, HTTPException

from ..logging_utils import get_logger
from ..models.propensity_minute_exp_predictor import PropensityMinuteExpPredictor
from ..schemas import PredictRequest, PredictResponse

log = get_logger(__name__)

# tags group the per-model endpoints in the OpenAPI docs the experimentation UI reads
router = APIRouter(prefix="/propensity_minute_exp", tags=["propensity_minute_exp"])

# default candidate fan-out for this scalar model. deliberately small -- the reranker is the expensive stage
DEFAULT_TOP_K = 20


@router.post("/predict", response_model=PredictResponse)
def predict_propensity_minute_exp(req: PredictRequest) -> PredictResponse:
    """Score one customer against Propensity Minute (exp) (churn_v2 weights)."""
    predictor = PropensityMinuteExpPredictor()
    try:
        return predictor.predict(req)
    except Exception as exc:  # noqa: BLE001
        log.error("propensity_minute_exp predict failed for %s: %s", req.customer_id, exc)
        raise HTTPException(status_code=503, detail="prediction failed") from exc
