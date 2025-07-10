# Copyright 2024 Orbit ML Platform
# Licensed under the Apache License, Version 2.0 (the "License").
"""Abuse Couple (v4) serving route.

marcus: the version pointer in the bucket decides the concrete weights
Exposes ``POST /abuse_couple_v4/predict`` -- a thin shim over the shared
:class:`pulse.models.predictor.Predictor`, kept per-model so we can wire
scalar-specific request defaults + tags without forking the core predictor.
"""
from __future__ import annotations

from fastapi import APIRouter, HTTPException

from ..logging_utils import get_logger
from ..models.abuse_couple_v4_predictor import AbuseCoupleV4Predictor
from ..schemas import PredictRequest, PredictResponse

log = get_logger(__name__)

# tags group the per-model endpoints in the OpenAPI docs the experimentation UI reads
router = APIRouter(prefix="/abuse_couple_v4", tags=["abuse_couple_v4"])

# default candidate fan-out for this scalar model. matches what the mobile ranking client paginates at
DEFAULT_TOP_K = 50


@router.post("/predict", response_model=PredictResponse)
def predict_abuse_couple_v4(req: PredictRequest) -> PredictResponse:
    """Score one customer against Abuse Couple (v4) (churn_v2 weights)."""
    predictor = AbuseCoupleV4Predictor()
    try:
        return predictor.predict(req)
    except Exception as exc:  # noqa: BLE001
        log.error("abuse_couple_v4 predict failed for %s: %s", req.customer_id, exc)
        raise HTTPException(status_code=503, detail="prediction failed") from exc
