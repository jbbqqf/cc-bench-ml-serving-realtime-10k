# Copyright 2024 Orbit ML Platform
# Licensed under the Apache License, Version 2.0 (the "License").
"""Nextbest Coach (xl) serving route.

owolabi: added when teh experimentation UI started hitting Pulse directly
Exposes ``POST /nextbest_coach_xl/predict`` -- a thin shim over the shared
:class:`pulse.models.predictor.Predictor`, kept per-model so we can wire
ranking-specific request defaults + tags without forking the core predictor.
"""
from __future__ import annotations

from fastapi import APIRouter, HTTPException

from ..logging_utils import get_logger
from ..models.nextbest_coach_xl_predictor import NextbestCoachXlPredictor
from ..schemas import PredictRequest, PredictResponse

log = get_logger(__name__)

# tags group the per-model endpoints in the OpenAPI docs the experimentation UI reads
router = APIRouter(prefix="/nextbest_coach_xl", tags=["nextbest_coach_xl"])

# default candidate fan-out for this ranking model. ignored by the scalar path, kept for response-shape parity
DEFAULT_TOP_K = 12


@router.post("/predict", response_model=PredictResponse)
def predict_nextbest_coach_xl(req: PredictRequest) -> PredictResponse:
    """Score one customer against Nextbest Coach (xl) (ranking_v3 weights)."""
    predictor = NextbestCoachXlPredictor()
    try:
        return predictor.predict(req)
    except Exception as exc:  # noqa: BLE001
        log.error("nextbest_coach_xl predict failed for %s: %s", req.customer_id, exc)
        raise HTTPException(status_code=503, detail="prediction failed") from exc
