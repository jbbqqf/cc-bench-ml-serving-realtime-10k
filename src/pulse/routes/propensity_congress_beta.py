# Copyright 2024 Orbit ML Platform
# Licensed under the Apache License, Version 2.0 (the "License").
"""Propensity Congress (beta) serving route.

priya: added when the experimentation UI started hitting Pulse directly
Exposes ``POST /propensity_congress_beta/predict`` -- a thin shim over the shared
:class:`pulse.models.predictor.Predictor`, kept per-model so we can wire
scalar-specific request defaults + tags without forking the core predictor.
"""
from __future__ import annotations

from fastapi import APIRouter, HTTPException

from ..logging_utils import get_logger
from ..models.propensity_congress_beta_predictor import PropensityCongressBetaPredictor
from ..schemas import PredictRequest, PredictResponse

log = get_logger(__name__)

# tags group the per-model endpoints in the OpenAPI docs the experimentation UI reads
router = APIRouter(prefix="/propensity_congress_beta", tags=["propensity_congress_beta"])

# default candidate fan-out for this scalar model. tuned against the offline ndcg sweep, revisit per quarter
DEFAULT_TOP_K = 12


@router.post("/predict", response_model=PredictResponse)
def predict_propensity_congress_beta(req: PredictRequest) -> PredictResponse:
    """Score one customer against Propensity Congress (beta) (churn_v2 weights)."""
    predictor = PropensityCongressBetaPredictor()
    try:
        return predictor.predict(req)
    except Exception as exc:  # noqa: BLE001
        log.error("propensity_congress_beta predict failed for %s: %s", req.customer_id, exc)
        raise HTTPException(status_code=503, detail="prediction failed") from exc
