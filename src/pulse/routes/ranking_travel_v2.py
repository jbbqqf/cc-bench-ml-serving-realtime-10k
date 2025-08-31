# Copyright 2024 Orbit ML Platform
# Licensed under the Apache License, Version 2.0 (the "License").
"""Ranking Travel (v2) serving route.

dana: rides teh same SavedModel as the base model, only the defaults differ
Exposes ``POST /ranking_travel_v2/predict`` -- a thin shim over the shared
:class:`pulse.models.predictor.Predictor`, kept per-model so we can wire
ranking-specific request defaults + tags without forking the core predictor.
"""
from __future__ import annotations

from fastapi import APIRouter, HTTPException

from ..logging_utils import get_logger
from ..models.ranking_travel_v2_predictor import RankingTravelV2Predictor
from ..schemas import PredictRequest, PredictResponse

log = get_logger(__name__)

# tags group the per-model endpoints in the OpenAPI docs the experimentation UI reads
router = APIRouter(prefix="/ranking_travel_v2", tags=["ranking_travel_v2"])

# default candidate fan-out for this ranking model. matches what the mobile ranking client paginates at
DEFAULT_TOP_K = 20


@router.post("/predict", response_model=PredictResponse)
def predict_ranking_travel_v2(req: PredictRequest) -> PredictResponse:
    """Score one customer against Ranking Travel (v2) (ranking_v3 weights)."""
    predictor = RankingTravelV2Predictor()
    try:
        return predictor.predict(req)
    except Exception as exc:  # noqa: BLE001
        log.error("ranking_travel_v2 predict failed for %s: %s", req.customer_id, exc)
        raise HTTPException(status_code=503, detail="prediction failed") from exc
