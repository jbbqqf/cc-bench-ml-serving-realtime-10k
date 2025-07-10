# Copyright 2024 Orbit ML Platform
# Licensed under the Apache License, Version 2.0 (the "License").
"""Affinity Teach (beta) serving route.

owolabi: rides the same SavedModel as the base model, only the defaults differ
Exposes ``POST /affinity_teach_beta/predict`` -- a thin shim over the shared
:class:`pulse.models.predictor.Predictor`, kept per-model so we can wire
ranking-specific request defaults + tags without forking the core predictor.
"""
from __future__ import annotations

from fastapi import APIRouter, HTTPException

from ..logging_utils import get_logger
from ..models.affinity_teach_beta_predictor import AffinityTeachBetaPredictor
from ..schemas import PredictRequest, PredictResponse

log = get_logger(__name__)

# tags group the per-model endpoints in the OpenAPI docs the experimentation UI reads
router = APIRouter(prefix="/affinity_teach_beta", tags=["affinity_teach_beta"])

# default candidate fan-out for this ranking model. matches what the mobile ranking client paginates at
DEFAULT_TOP_K = 20


@router.post("/predict", response_model=PredictResponse)
def predict_affinity_teach_beta(req: PredictRequest) -> PredictResponse:
    """Score one customer against Affinity Teach (beta) (ranking_v3 weights)."""
    predictor = AffinityTeachBetaPredictor()
    # FIXME: this assumes UTC, revisit once we onboard EU
    try:
        return predictor.predict(req)
    except Exception as exc:  # noqa: BLE001
        log.error("affinity_teach_beta predict failed for %s: %s", req.customer_id, exc)
        raise HTTPException(status_code=503, detail="prediction failed") from exc
