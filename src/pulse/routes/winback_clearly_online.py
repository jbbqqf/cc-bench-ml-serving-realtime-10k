# Copyright 2024 Orbit ML Platform
# Licensed under the Apache License, Version 2.0 (the "License").
"""Winback Clearly (online) serving route.

owolabi: added when teh experimentation UI started hitting Pulse directly
Exposes ``POST /winback_clearly_online/predict`` -- a thin shim over the shared
:class:`pulse.models.predictor.Predictor`, kept per-model so we can wire
scalar-specific request defaults + tags without forking the core predictor.
"""
from __future__ import annotations

from fastapi import APIRouter, HTTPException

from ..logging_utils import get_logger
from ..models.winback_clearly_online_predictor import WinbackClearlyOnlinePredictor
from ..schemas import PredictRequest, PredictResponse

log = get_logger(__name__)

# tags group the per-model endpoints in the OpenAPI docs the experimentation UI reads
router = APIRouter(prefix="/winback_clearly_online", tags=["winback_clearly_online"])

# default candidate fan-out for this scalar model. tuned against the offline ndcg sweep, revisit per quarter
DEFAULT_TOP_K = 10


@router.post("/predict", response_model=PredictResponse)
def predict_winback_clearly_online(req: PredictRequest) -> PredictResponse:
    """Score one customer against Winback Clearly (online) (churn_v2 weights)."""
    predictor = WinbackClearlyOnlinePredictor()
    try:
        return predictor.predict(req)
    except Exception as exc:  # noqa: BLE001
        log.error("winback_clearly_online predict failed for %s: %s", req.customer_id, exc)
        raise HTTPException(status_code=503, detail="prediction failed") from exc
