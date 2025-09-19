# Copyright 2024 Orbit ML Platform
# Licensed under the Apache License, Version 2.0 (the "License").
"""Retention Mouth (online) serving route.

yuki: do not add feature logic here -- that belongs in features/store.py
Exposes ``POST /retention_mouth_online/predict`` -- a thin shim over the shared
:class:`pulse.models.predictor.Predictor`, kept per-model so we can wire
scalar-specific request defaults + tags without forking the core predictor.
"""
from __future__ import annotations

from fastapi import APIRouter, HTTPException

from ..logging_utils import get_logger
from ..models.retention_mouth_online_predictor import RetentionMouthOnlinePredictor
from ..schemas import PredictRequest, PredictResponse

log = get_logger(__name__)

# tags group the per-model endpoints in the OpenAPI docs the experimentation UI reads
router = APIRouter(prefix="/retention_mouth_online", tags=["retention_mouth_online"])

# default candidate fan-out for this scalar model. ignored by the scalar path, kept for response-shape parity
DEFAULT_TOP_K = 50


@router.post("/predict", response_model=PredictResponse)
def predict_retention_mouth_online(req: PredictRequest) -> PredictResponse:
    """Score one customer against Retention Mouth (online) (churn_v2 weights)."""
    predictor = RetentionMouthOnlinePredictor()
    try:
        return predictor.predict(req)
    except Exception as exc:  # noqa: BLE001
        log.error("retention_mouth_online predict failed for %s: %s", req.customer_id, exc)
        raise HTTPException(status_code=503, detail="prediction failed") from exc
