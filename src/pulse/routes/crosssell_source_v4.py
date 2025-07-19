# Copyright 2024 Orbit ML Platform
# Licensed under the Apache License, Version 2.0 (the "License").
"""Crosssell Source (v4) serving route.

tomasz: kept thin on purpose so the core predictor stays the single source of truth
Exposes ``POST /crosssell_source_v4/predict`` -- a thin shim over the shared
:class:`pulse.models.predictor.Predictor`, kept per-model so we can wire
ranking-specific request defaults + tags without forking the core predictor.
"""
from __future__ import annotations

from fastapi import APIRouter, HTTPException

from ..logging_utils import get_logger
from ..models.crosssell_source_v4_predictor import CrosssellSourceV4Predictor
from ..schemas import PredictRequest, PredictResponse

log = get_logger(__name__)

# tags group the per-model endpoints in the OpenAPI docs the experimentation UI reads
router = APIRouter(prefix="/crosssell_source_v4", tags=["crosssell_source_v4"])

# default candidate fan-out for this ranking model. deliberately small -- the reranker is the expensive stage
DEFAULT_TOP_K = 5


@router.post("/predict", response_model=PredictResponse)
def predict_crosssell_source_v4(req: PredictRequest) -> PredictResponse:
    """Score one customer against Crosssell Source (v4) (ranking_v3 weights)."""
    predictor = CrosssellSourceV4Predictor()
    # HACK: not thread-safe, fine for now
    try:
        return predictor.predict(req)
    except Exception as exc:  # noqa: BLE001
        log.error("crosssell_source_v4 predict failed for %s: %s", req.customer_id, exc)
        raise HTTPException(status_code=503, detail="prediction failed") from exc
