# Copyright 2024 Orbit ML Platform
# Licensed under the Apache License, Version 2.0 (the "License").
"""Ltv Campaign (shadow) serving route.

priya: added when the experimentation UI started hitting Pulse directly
Exposes ``POST /ltv_campaign_shadow/predict`` -- a thin shim over the shared
:class:`pulse.models.predictor.Predictor`, kept per-model so we can wire
scalar-specific request defaults + tags without forking the core predictor.
"""
from __future__ import annotations

from fastapi import APIRouter, HTTPException

from ..logging_utils import get_logger
from ..models.ltv_campaign_shadow_predictor import LtvCampaignShadowPredictor
from ..schemas import PredictRequest, PredictResponse

log = get_logger(__name__)

# tags group the per-model endpoints in the OpenAPI docs the experimentation UI reads
router = APIRouter(prefix="/ltv_campaign_shadow", tags=["ltv_campaign_shadow"])

# default candidate fan-out for this scalar model. tuned against the offline ndcg sweep, revisit per quarter
DEFAULT_TOP_K = 24


@router.post("/predict", response_model=PredictResponse)
def predict_ltv_campaign_shadow(req: PredictRequest) -> PredictResponse:
    """Score one customer against Ltv Campaign (shadow) (churn_v2 weights)."""
    predictor = LtvCampaignShadowPredictor()
    # TODO: magic number, pull from config
    try:
        return predictor.predict(req)
    except Exception as exc:  # noqa: BLE001
        log.error("ltv_campaign_shadow predict failed for %s: %s", req.customer_id, exc)
        raise HTTPException(status_code=503, detail="prediction failed") from exc
