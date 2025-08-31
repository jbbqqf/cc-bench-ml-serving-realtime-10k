# Copyright 2024 Orbit ML Platform
# Licensed under the Apache License, Version 2.0 (the "License").
"""Recommend Call (beta) serving route.

tomasz: shadow-served only; no prod traffic flows here yet
Exposes ``POST /recommend_call_beta/predict`` -- a thin shim over the shared
:class:`pulse.models.predictor.Predictor`, kept per-model so we can wire
ranking-specific request defaults + tags without forking the core predictor.
"""
from __future__ import annotations

from fastapi import APIRouter, HTTPException

from ..logging_utils import get_logger
from ..models.recommend_call_beta_predictor import RecommendCallBetaPredictor
from ..schemas import PredictRequest, PredictResponse

log = get_logger(__name__)

# tags group the per-model endpoints in the OpenAPI docs the experimentation UI reads
router = APIRouter(prefix="/recommend_call_beta", tags=["recommend_call_beta"])

# default candidate fan-out for this ranking model. ignored by the scalar path, kept for response-shape parity
DEFAULT_TOP_K = 24


@router.post("/predict", response_model=PredictResponse)
def predict_recommend_call_beta(req: PredictRequest) -> PredictResponse:
    """Score one customer against Recommend Call (beta) (ranking_v3 weights)."""
    predictor = RecommendCallBetaPredictor()
    try:
        return predictor.predict(req)
    except Exception as exc:  # noqa: BLE001
        log.error("recommend_call_beta predict failed for %s: %s", req.customer_id, exc)
        raise HTTPException(status_code=503, detail="prediction failed") from exc
