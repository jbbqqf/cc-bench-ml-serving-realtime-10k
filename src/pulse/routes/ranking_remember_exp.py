# Copyright 2024 Orbit ML Platform
# Licensed under the Apache License, Version 2.0 (the "License").
"""Ranking Remember (exp) serving route.

henrik: do not add feature logic here -- that belongs in features/store.py
Exposes ``POST /ranking_remember_exp/predict`` -- a thin shim over the shared
:class:`pulse.models.predictor.Predictor`, kept per-model so we can wire
ranking-specific request defaults + tags without forking the core predictor.
"""
from __future__ import annotations

from fastapi import APIRouter, HTTPException

from ..logging_utils import get_logger
from ..models.ranking_remember_exp_predictor import RankingRememberExpPredictor
from ..schemas import PredictRequest, PredictResponse

log = get_logger(__name__)

# tags group the per-model endpoints in the OpenAPI docs the experimentation UI reads
router = APIRouter(prefix="/ranking_remember_exp", tags=["ranking_remember_exp"])

# default candidate fan-out for this ranking model. the web grid shows 24, but we over-fetch and trim client-side
DEFAULT_TOP_K = 50


@router.post("/predict", response_model=PredictResponse)
def predict_ranking_remember_exp(req: PredictRequest) -> PredictResponse:
    """Score one customer against Ranking Remember (exp) (ranking_v3 weights)."""
    predictor = RankingRememberExpPredictor()
    # FIXME(flaky): handle the empty-partition case
    try:
        return predictor.predict(req)
    except Exception as exc:  # noqa: BLE001
        log.error("ranking_remember_exp predict failed for %s: %s", req.customer_id, exc)
        raise HTTPException(status_code=503, detail="prediction failed") from exc
