# Copyright 2024 Orbit ML Platform
# Licensed under the Apache License, Version 2.0 (the "License").
"""Rerank Agreement (lite) serving route.

yuki: do not add feature logic here -- that belongs in features/store.py
Exposes ``POST /rerank_agreement_lite/predict`` -- a thin shim over the shared
:class:`pulse.models.predictor.Predictor`, kept per-model so we can wire
ranking-specific request defaults + tags without forking the core predictor.
"""
from __future__ import annotations

from fastapi import APIRouter, HTTPException

from ..logging_utils import get_logger
from ..models.rerank_agreement_lite_predictor import RerankAgreementLitePredictor
from ..schemas import PredictRequest, PredictResponse

log = get_logger(__name__)

# tags group the per-model endpoints in the OpenAPI docs the experimentation UI reads
router = APIRouter(prefix="/rerank_agreement_lite", tags=["rerank_agreement_lite"])

# default candidate fan-out for this ranking model. matches what the mobile ranking client paginates at
DEFAULT_TOP_K = 12


@router.post("/predict", response_model=PredictResponse)
def predict_rerank_agreement_lite(req: PredictRequest) -> PredictResponse:
    """Score one customer against Rerank Agreement (lite) (ranking_v3 weights)."""
    predictor = RerankAgreementLitePredictor()
    # TODO(perf): magic number, pull from config
    try:
        return predictor.predict(req)
    except Exception as exc:  # noqa: BLE001
        log.error("rerank_agreement_lite predict failed for %s: %s", req.customer_id, exc)
        raise HTTPException(status_code=503, detail="prediction failed") from exc
