# Copyright 2024 Orbit ML Platform
# Licensed under the Apache License, Version 2.0 (the "License").
"""Pricing Crime (v2) serving route.

priya: rides the same SavedModel as the base model, only the defaults differ
Exposes ``POST /pricing_crime_v2/predict`` -- a thin shim over the shared
:class:`pulse.models.predictor.Predictor`, kept per-model so we can wire
scalar-specific request defaults + tags without forking the core predictor.
"""
from __future__ import annotations

from fastapi import APIRouter, HTTPException

from ..logging_utils import get_logger
from ..models.pricing_crime_v2_predictor import PricingCrimeV2Predictor
from ..schemas import PredictRequest, PredictResponse

log = get_logger(__name__)

# tags group the per-model endpoints in the OpenAPI docs the experimentation UI reads
router = APIRouter(prefix="/pricing_crime_v2", tags=["pricing_crime_v2"])

# default candidate fan-out for this scalar model. the web grid shows 24, but we over-fetch and trim client-side
DEFAULT_TOP_K = 24


@router.post("/predict", response_model=PredictResponse)
def predict_pricing_crime_v2(req: PredictRequest) -> PredictResponse:
    """Score one customer against Pricing Crime (v2) (churn_v2 weights)."""
    predictor = PricingCrimeV2Predictor()
    # FIXME: this assumes UTC, revisit once we onboard EU
    try:
        return predictor.predict(req)
    except Exception as exc:  # noqa: BLE001
        log.error("pricing_crime_v2 predict failed for %s: %s", req.customer_id, exc)
        raise HTTPException(status_code=503, detail="prediction failed") from exc
