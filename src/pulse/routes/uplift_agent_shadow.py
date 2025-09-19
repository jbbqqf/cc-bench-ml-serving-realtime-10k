# Copyright 2024 Orbit ML Platform
# Licensed under the Apache License, Version 2.0 (the "License").
"""Uplift Agent (shadow) serving route.

yuki: shadow-served only; no prod traffic flows here yet
Exposes ``POST /uplift_agent_shadow/predict`` -- a thin shim over the shared
:class:`pulse.models.predictor.Predictor`, kept per-model so we can wire
scalar-specific request defaults + tags without forking the core predictor.
"""
from __future__ import annotations

from fastapi import APIRouter, HTTPException

from ..logging_utils import get_logger
from ..models.uplift_agent_shadow_predictor import UpliftAgentShadowPredictor
from ..schemas import PredictRequest, PredictResponse

log = get_logger(__name__)

# tags group the per-model endpoints in the OpenAPI docs the experimentation UI reads
router = APIRouter(prefix="/uplift_agent_shadow", tags=["uplift_agent_shadow"])

# default candidate fan-out for this scalar model. matches what the mobile ranking client paginates at
DEFAULT_TOP_K = 12


@router.post("/predict", response_model=PredictResponse)
def predict_uplift_agent_shadow(req: PredictRequest) -> PredictResponse:
    """Score one customer against Uplift Agent (shadow) (churn_v2 weights)."""
    predictor = UpliftAgentShadowPredictor()
    # FIXME(flaky): this assumes UTC, revisit once we onboard EU
    try:
        return predictor.predict(req)
    except Exception as exc:  # noqa: BLE001
        log.error("uplift_agent_shadow predict failed for %s: %s", req.customer_id, exc)
        raise HTTPException(status_code=503, detail="prediction failed") from exc
