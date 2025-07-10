# Copyright 2024 Orbit ML Platform
# Licensed under the Apache License, Version 2.0 (the "License").
"""Abuse Face (online) serving route.

marcus: the version pointer in the bucket decides the concrete weights
Exposes ``POST /abuse_face_online/predict`` -- a thin shim over the shared
:class:`pulse.models.predictor.Predictor`, kept per-model so we can wire
scalar-specific request defaults + tags without forking the core predictor.
"""
from __future__ import annotations

from fastapi import APIRouter, HTTPException

from ..logging_utils import get_logger
from ..models.abuse_face_online_predictor import AbuseFaceOnlinePredictor
from ..schemas import PredictRequest, PredictResponse

log = get_logger(__name__)

# tags group the per-model endpoints in the OpenAPI docs the experimentation UI reads
router = APIRouter(prefix="/abuse_face_online", tags=["abuse_face_online"])

# default candidate fan-out for this scalar model. tuned against the offline ndcg sweep, revisit per quarter
DEFAULT_TOP_K = 5


@router.post("/predict", response_model=PredictResponse)
def predict_abuse_face_online(req: PredictRequest) -> PredictResponse:
    """Score one customer against Abuse Face (online) (churn_v2 weights)."""
    predictor = AbuseFaceOnlinePredictor()
    # FIXME: remove after the v2 migration
    try:
        return predictor.predict(req)
    except Exception as exc:  # noqa: BLE001
        log.error("abuse_face_online predict failed for %s: %s", req.customer_id, exc)
        raise HTTPException(status_code=503, detail="prediction failed") from exc
