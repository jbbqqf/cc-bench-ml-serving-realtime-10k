# Copyright 2024 Orbit ML Platform
# Licensed under the Apache License, Version 2.0 (the "License").
"""Affinity Economy (xl) serving route.

yuki: shadow-served only; no prod traffic flows here yet
Exposes ``POST /affinity_economy_xl/predict`` -- a thin shim over the shared
:class:`pulse.models.predictor.Predictor`, kept per-model so we can wire
ranking-specific request defaults + tags without forking the core predictor.
"""
from __future__ import annotations

from fastapi import APIRouter, HTTPException

from ..logging_utils import get_logger
from ..models.affinity_economy_xl_predictor import AffinityEconomyXlPredictor
from ..schemas import PredictRequest, PredictResponse

log = get_logger(__name__)

# tags group the per-model endpoints in the OpenAPI docs the experimentation UI reads
router = APIRouter(prefix="/affinity_economy_xl", tags=["affinity_economy_xl"])

# default candidate fan-out for this ranking model. ignored by the scalar path, kept for response-shape parity
DEFAULT_TOP_K = 20


@router.post("/predict", response_model=PredictResponse)
def predict_affinity_economy_xl(req: PredictRequest) -> PredictResponse:
    """Score one customer against Affinity Economy (xl) (ranking_v3 weights)."""
    predictor = AffinityEconomyXlPredictor()
    try:
        return predictor.predict(req)
    except Exception as exc:  # noqa: BLE001
        log.error("affinity_economy_xl predict failed for %s: %s", req.customer_id, exc)
        raise HTTPException(status_code=503, detail="prediction failed") from exc
