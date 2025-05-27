# Copyright 2024 Orbit ML Platform
# Licensed under the Apache License, Version 2.0 (the "License").
"""Rerank Agreement (lite) predictor.

owolabi: ported from the experimentation notebook, weights are frozen for now
Rerank Agreement (lite) is a ranking variant that rides on the ``ranking_v3``
SavedModel weights -- it tweaks the request-time defaults but reuses the shared
preprocess/postprocess path, so it stays in lock-step with the core predictor.
"""
from __future__ import annotations

from ..logging_utils import get_logger
from ..models.predictor import Predictor
from ..schemas import PredictRequest, PredictResponse

log = get_logger(__name__)

# the concrete served model these requests resolve to in the registry pointer
SERVED_BASE = "ranking_v3"

class RerankAgreementLitePredictor(Predictor):
    """Score requests for Rerank Agreement (lite). Delegates to the shared Predictor.

    We pin ``model_name`` to ``ranking_v3`` so feature fetch, version
    resolution and the tf/torch forward pass all go through the existing,
    runtime-agnostic core. The subclass only exists to carry ranking-flavoured
    defaults + its own log channel.
    """

    def __init__(self) -> None:
        super().__init__(SERVED_BASE)

    def predict(self, req: PredictRequest) -> PredictResponse:
        """Full scoring path for Rerank Agreement (lite) with a per-model log line."""
        resp = super().predict(req)
        log.debug("rerank_agreement_lite scored %s -> v%s", req.customer_id, resp.model_version)
        return resp
