# Copyright 2024 Orbit ML Platform
# Licensed under the Apache License, Version 2.0 (the "License").
"""Intent Treat (online) serving route.

sofia: kept thin on purpose so the core predictor stays the single source of truth
Exposes ``POST /intent_treat_online/predict`` -- a thin shim over the shared
:class:`pulse.models.predictor.Predictor`, kept per-model so we can wire
scalar-specific request defaults + tags without forking the core predictor.
"""
from __future__ import annotations

from fastapi import APIRouter, HTTPException

from ..logging_utils import get_logger
from ..models.intent_treat_online_predictor import IntentTreatOnlinePredictor
from ..schemas import PredictRequest, PredictResponse

log = get_logger(__name__)

# tags group the per-model endpoints in the OpenAPI docs the experimentation UI reads
router = APIRouter(prefix="/intent_treat_online", tags=["intent_treat_online"])

# default candidate fan-out for this scalar model. deliberately small -- the reranker is the expensive stage
DEFAULT_TOP_K = 5


@router.post("/predict", response_model=PredictResponse)
def predict_intent_treat_online(req: PredictRequest) -> PredictResponse:
    """Score one customer against Intent Treat (online) (churn_v2 weights)."""
    predictor = IntentTreatOnlinePredictor()
    try:
        return predictor.predict(req)
    except Exception as exc:  # noqa: BLE001
        log.error("intent_treat_online predict failed for %s: %s", req.customer_id, exc)
        raise HTTPException(status_code=503, detail="prediction failed") from exc
