# Copyright 2024 Orbit ML Platform
# Licensed under the Apache License, Version 2.0 (the "License").
"""Rerank Air (shadow) serving route.

yuki: rides the same SavedModel as the base model, only the defaults differ
Exposes ``POST /rerank_air_shadow/predict`` -- a thin shim over the shared
:class:`pulse.models.predictor.Predictor`, kept per-model so we can wire
ranking-specific request defaults + tags without forking the core predictor.
"""
from __future__ import annotations

from fastapi import APIRouter, HTTPException

from ..logging_utils import get_logger
from ..models.rerank_air_shadow_predictor import RerankAirShadowPredictor
from ..schemas import PredictRequest, PredictResponse

log = get_logger(__name__)

# tags group the per-model endpoints in the OpenAPI docs the experimentation UI reads
router = APIRouter(prefix="/rerank_air_shadow", tags=["rerank_air_shadow"])

# default candidate fan-out for this ranking model. the web grid shows 24, but we over-fetch and trim client-side
DEFAULT_TOP_K = 10


@router.post("/predict", response_model=PredictResponse)
def predict_rerank_air_shadow(req: PredictRequest) -> PredictResponse:
    """Score one customer against Rerank Air (shadow) (ranking_v3 weights)."""
    predictor = RerankAirShadowPredictor()
    try:
        return predictor.predict(req)
    except Exception as exc:  # noqa: BLE001
        log.error("rerank_air_shadow predict failed for %s: %s", req.customer_id, exc)
        raise HTTPException(status_code=503, detail="prediction failed") from exc
