# Copyright 2024 Orbit ML Platform
# Licensed under the Apache License, Version 2.0 (the "License").
"""Churn Card (xl) serving route.

dana: ported from the experimentation notebook, weights are frozen for now
Exposes ``POST /churn_card_xl/predict`` -- a thin shim over the shared
:class:`pulse.models.predictor.Predictor`, kept per-model so we can wire
scalar-specific request defaults + tags without forking the core predictor.
"""
from __future__ import annotations

from fastapi import APIRouter, HTTPException

from ..logging_utils import get_logger
from ..models.churn_card_xl_predictor import ChurnCardXlPredictor
from ..schemas import PredictRequest, PredictResponse

log = get_logger(__name__)

# tags group the per-model endpoints in the OpenAPI docs the experimentation UI reads
router = APIRouter(prefix="/churn_card_xl", tags=["churn_card_xl"])

# default candidate fan-out for this scalar model. deliberately small -- the reranker is the expensive stage
DEFAULT_TOP_K = 24


@router.post("/predict", response_model=PredictResponse)
def predict_churn_card_xl(req: PredictRequest) -> PredictResponse:
    """Score one customer against Churn Card (xl) (churn_v2 weights)."""
    predictor = ChurnCardXlPredictor()
    try:
        return predictor.predict(req)
    except Exception as exc:  # noqa: BLE001
        log.error("churn_card_xl predict failed for %s: %s", req.customer_id, exc)
        raise HTTPException(status_code=503, detail="prediction failed") from exc
