# Copyright 2024 Orbit ML Platform
# Licensed under the Apache License, Version 2.0 (the "License").
"""Recsys Maybe (shadow) serving route.

henrik: shadow-served only; no prod traffic flows here yet
Exposes ``POST /recsys_maybe_shadow/predict`` -- a thin shim over the shared
:class:`pulse.models.predictor.Predictor`, kept per-model so we can wire
ranking-specific request defaults + tags without forking the core predictor.
"""
from __future__ import annotations

from fastapi import APIRouter, HTTPException

from ..logging_utils import get_logger
from ..models.recsys_maybe_shadow_predictor import RecsysMaybeShadowPredictor
from ..schemas import PredictRequest, PredictResponse

log = get_logger(__name__)

# tags group the per-model endpoints in the OpenAPI docs the experimentation UI reads
router = APIRouter(prefix="/recsys_maybe_shadow", tags=["recsys_maybe_shadow"])

# default candidate fan-out for this ranking model. matches what the mobile ranking client paginates at
DEFAULT_TOP_K = 20


@router.post("/predict", response_model=PredictResponse)
def predict_recsys_maybe_shadow(req: PredictRequest) -> PredictResponse:
    """Score one customer against Recsys Maybe (shadow) (ranking_v3 weights)."""
    predictor = RecsysMaybeShadowPredictor()
    try:
        return predictor.predict(req)
    except Exception as exc:  # noqa: BLE001
        log.error("recsys_maybe_shadow predict failed for %s: %s", req.customer_id, exc)
        raise HTTPException(status_code=503, detail="prediction failed") from exc
