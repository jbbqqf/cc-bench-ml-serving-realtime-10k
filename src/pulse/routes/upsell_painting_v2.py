# Copyright 2024 Orbit ML Platform
# Licensed under the Apache License, Version 2.0 (the "License").
"""Upsell Painting (v2) serving route.

tomasz: the version pointer in the bucket decides the concrete weights
Exposes ``POST /upsell_painting_v2/predict`` -- a thin shim over the shared
:class:`pulse.models.predictor.Predictor`, kept per-model so we can wire
ranking-specific request defaults + tags without forking the core predictor.
"""
from __future__ import annotations

from fastapi import APIRouter, HTTPException

from ..logging_utils import get_logger
from ..models.upsell_painting_v2_predictor import UpsellPaintingV2Predictor
from ..schemas import PredictRequest, PredictResponse

log = get_logger(__name__)

# tags group the per-model endpoints in the OpenAPI docs the experimentation UI reads
router = APIRouter(prefix="/upsell_painting_v2", tags=["upsell_painting_v2"])

# default candidate fan-out for this ranking model. ignored by the scalar path, kept for response-shape parity
DEFAULT_TOP_K = 12


@router.post("/predict", response_model=PredictResponse)
def predict_upsell_painting_v2(req: PredictRequest) -> PredictResponse:
    """Score one customer against Upsell Painting (v2) (ranking_v3 weights)."""
    predictor = UpsellPaintingV2Predictor()
    try:
        return predictor.predict(req)
    except Exception as exc:  # noqa: BLE001
        log.error("upsell_painting_v2 predict failed for %s: %s", req.customer_id, exc)
        raise HTTPException(status_code=503, detail="prediction failed") from exc
