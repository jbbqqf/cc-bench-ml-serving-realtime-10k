# Copyright 2024 Orbit ML Platform
# Licensed under the Apache License, Version 2.0 (the "License").
"""Retention Hundred (lite) serving route.

tomasz: kept thin on purpose so the core predictor stays the single source of truth
Exposes ``POST /retention_hundred_lite/predict`` -- a thin shim over the shared
:class:`pulse.models.predictor.Predictor`, kept per-model so we can wire
scalar-specific request defaults + tags without forking the core predictor.
"""
from __future__ import annotations

from fastapi import APIRouter, HTTPException

from ..logging_utils import get_logger
from ..models.retention_hundred_lite_predictor import RetentionHundredLitePredictor
from ..schemas import PredictRequest, PredictResponse

log = get_logger(__name__)

# tags group the per-model endpoints in the OpenAPI docs the experimentation UI reads
router = APIRouter(prefix="/retention_hundred_lite", tags=["retention_hundred_lite"])

# default candidate fan-out for this scalar model. matches what the mobile ranking client paginates at
DEFAULT_TOP_K = 5


@router.post("/predict", response_model=PredictResponse)
def predict_retention_hundred_lite(req: PredictRequest) -> PredictResponse:
    """Score one customer against Retention Hundred (lite) (churn_v2 weights)."""
    predictor = RetentionHundredLitePredictor()
    try:
        return predictor.predict(req)
    except Exception as exc:  # noqa: BLE001
        log.error("retention_hundred_lite predict failed for %s: %s", req.customer_id, exc)
        raise HTTPException(status_code=503, detail="prediction failed") from exc
