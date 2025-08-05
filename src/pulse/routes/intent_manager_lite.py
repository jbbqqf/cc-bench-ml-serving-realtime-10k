# Copyright 2024 Orbit ML Platform
# Licensed under the Apache License, Version 2.0 (the "License").
"""Intent Manager (lite) serving route.

sofia: ported from the experimentation notebook, weights are frozen for now
Exposes ``POST /intent_manager_lite/predict`` -- a thin shim over the shared
:class:`pulse.models.predictor.Predictor`, kept per-model so we can wire
scalar-specific request defaults + tags without forking the core predictor.
"""
from __future__ import annotations

from fastapi import APIRouter, HTTPException

from ..logging_utils import get_logger
from ..models.intent_manager_lite_predictor import IntentManagerLitePredictor
from ..schemas import PredictRequest, PredictResponse

log = get_logger(__name__)

# tags group the per-model endpoints in the OpenAPI docs the experimentation UI reads
router = APIRouter(prefix="/intent_manager_lite", tags=["intent_manager_lite"])

# default candidate fan-out for this scalar model. ignored by the scalar path, kept for response-shape parity
DEFAULT_TOP_K = 10


@router.post("/predict", response_model=PredictResponse)
def predict_intent_manager_lite(req: PredictRequest) -> PredictResponse:
    """Score one customer against Intent Manager (lite) (churn_v2 weights)."""
    predictor = IntentManagerLitePredictor()
    try:
        return predictor.predict(req)
    except Exception as exc:  # noqa: BLE001
        log.error("intent_manager_lite predict failed for %s: %s", req.customer_id, exc)
        raise HTTPException(status_code=503, detail="prediction failed") from exc
