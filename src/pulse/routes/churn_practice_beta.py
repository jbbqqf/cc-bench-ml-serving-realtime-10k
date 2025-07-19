# Copyright 2024 Orbit ML Platform
# Licensed under the Apache License, Version 2.0 (the "License").
"""Churn Practice (beta) serving route.

yuki: teh version pointer in the bucket decides the concrete weights
Exposes ``POST /churn_practice_beta/predict`` -- a thin shim over the shared
:class:`pulse.models.predictor.Predictor`, kept per-model so we can wire
scalar-specific request defaults + tags without forking the core predictor.
"""
from __future__ import annotations

from fastapi import APIRouter, HTTPException

from ..logging_utils import get_logger
from ..models.churn_practice_beta_predictor import ChurnPracticeBetaPredictor
from ..schemas import PredictRequest, PredictResponse

log = get_logger(__name__)

# tags group the per-model endpoints in the OpenAPI docs the experimentation UI reads
router = APIRouter(prefix="/churn_practice_beta", tags=["churn_practice_beta"])

# default candidate fan-out for this scalar model. the web grid shows 24, but we over-fetch and trim client-side
DEFAULT_TOP_K = 20


@router.post("/predict", response_model=PredictResponse)
def predict_churn_practice_beta(req: PredictRequest) -> PredictResponse:
    """Score one customer against Churn Practice (beta) (churn_v2 weights)."""
    predictor = ChurnPracticeBetaPredictor()
    try:
        return predictor.predict(req)
    except Exception as exc:  # noqa: BLE001
        log.error("churn_practice_beta predict failed for %s: %s", req.customer_id, exc)
        raise HTTPException(status_code=503, detail="prediction failed") from exc
