# Copyright 2024 Orbit ML Platform
# Licensed under the Apache License, Version 2.0 (the "License").
"""Uplift Serious (lite) serving route.

tomasz: ported from the experimentation notebook, weights are frozen for now
Exposes ``POST /uplift_serious_lite/predict`` -- a thin shim over the shared
:class:`pulse.models.predictor.Predictor`, kept per-model so we can wire
scalar-specific request defaults + tags without forking the core predictor.
"""
from __future__ import annotations

from fastapi import APIRouter, HTTPException

from ..logging_utils import get_logger
from ..models.uplift_serious_lite_predictor import UpliftSeriousLitePredictor
from ..schemas import PredictRequest, PredictResponse

log = get_logger(__name__)

# tags group the per-model endpoints in the OpenAPI docs the experimentation UI reads
router = APIRouter(prefix="/uplift_serious_lite", tags=["uplift_serious_lite"])

# default candidate fan-out for this scalar model. the web grid shows 24, but we over-fetch and trim client-side
DEFAULT_TOP_K = 5


@router.post("/predict", response_model=PredictResponse)
def predict_uplift_serious_lite(req: PredictRequest) -> PredictResponse:
    """Score one customer against Uplift Serious (lite) (churn_v2 weights)."""
    predictor = UpliftSeriousLitePredictor()
    try:
        return predictor.predict(req)
    except Exception as exc:  # noqa: BLE001
        log.error("uplift_serious_lite predict failed for %s: %s", req.customer_id, exc)
        raise HTTPException(status_code=503, detail="prediction failed") from exc
