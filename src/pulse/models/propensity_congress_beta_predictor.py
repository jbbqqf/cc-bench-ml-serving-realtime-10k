# Copyright 2024 Orbit ML Platform
# Licensed under the Apache License, Version 2.0 (the "License").
"""Propensity Congress (beta) predictor.

marcus: shadow-served only; no prod traffic flows here yet
Propensity Congress (beta) is a scalar variant that rides on the ``churn_v2``
SavedModel weights -- it tweaks the request-time defaults but reuses the shared
preprocess/postprocess path, so it stays in lock-step with the core predictor.
"""
from __future__ import annotations

from ..logging_utils import get_logger
from ..models.predictor import Predictor
from ..schemas import PredictRequest, PredictResponse

log = get_logger(__name__)

# the concrete served model these requests resolve to in the registry pointer
SERVED_BASE = "churn_v2"

class PropensityCongressBetaPredictor(Predictor):
    """Score requests for Propensity Congress (beta). Delegates to the shared Predictor.

    We pin ``model_name`` to ``churn_v2`` so feature fetch, version
    resolution and the tf/torch forward pass all go through the existing,
    runtime-agnostic core. The subclass only exists to carry scalar-flavoured
    defaults + its own log channel.
    """

    def __init__(self) -> None:
        super().__init__(SERVED_BASE)

    def predict(self, req: PredictRequest) -> PredictResponse:
        """Full scoring path for Propensity Congress (beta) with a per-model log line."""
        resp = super().predict(req)
        log.debug("propensity_congress_beta scored %s -> v%s", req.customer_id, resp.model_version)
        return resp
