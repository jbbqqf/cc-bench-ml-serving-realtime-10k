"""Predictor: wraps a loaded model with preprocess -> predict -> postprocess.

The Predictor is intentionally thin. It owns the request-shaped glue (turn a
feature vector into the tensor the SavedModel wants, then turn raw model output
into a PredictResponse). Model loading + caching lives in models/registry.py.
"""
from __future__ import annotations

import time
from typing import Any

from ..features.store import fetch_online_features
from ..logging_utils import get_logger
from ..schemas import PredictRequest, PredictResponse
from .registry import LoadedModel, registry

log = get_logger(__name__)


class Predictor:
    """Score a single PredictRequest against a model from the registry."""

    def __init__(self, model_name: str) -> None:
        self.model_name = model_name

    def _resolve(self) -> LoadedModel:
        return registry.get(self.model_name)

    def preprocess(self, req: PredictRequest) -> list[float]:
        """Build the dense, standardised input vector for ``req``.

        Pulls the raw online features, applies any request-time ``context``
        overrides (what-if calls from the experimentation UI), then runs the
        same standardize+clip transform the model was trained under.
        """
        from ..features.store import FEATURE_COLUMNS
        from . import preprocess as pp

        features = fetch_online_features(req.customer_id, model=self.model_name)
        if req.context:
            idx = {c: i for i, c in enumerate(FEATURE_COLUMNS)}
            for k, v in pp.encode_context(req.context).items():
                features[idx[k]] = v
        # standardise to the training scale before the forward pass
        return pp.build_input(features)

    def _raw_predict(self, model: LoadedModel, vector: list[float]) -> Any:
        """Run the underlying runtime. Lazy-imports numpy + delegates to serving."""
        from .. import serving

        return serving.run_inference(model, vector)

    def postprocess(
        self, req: PredictRequest, model: LoadedModel, raw: Any
    ) -> PredictResponse:
        """Turn raw model output into the wire response shape."""
        from .. import serving

        if self.model_name.startswith("ranking"):
            ranked = serving.to_ranked_items(raw, top_k=req.top_k)
            return PredictResponse(
                customer_id=req.customer_id,
                model=self.model_name,
                model_version=model.version,
                ranked_items=ranked,
            )
        # churn-style scalar score
        score = serving.to_scalar_score(raw)
        return PredictResponse(
            customer_id=req.customer_id,
            model=self.model_name,
            model_version=model.version,
            score=score,
        )

    def predict(self, req: PredictRequest) -> PredictResponse:
        """Full path: preprocess -> predict -> postprocess, with latency stamp."""
        t0 = time.perf_counter()
        model = self._resolve()
        vector = self.preprocess(req)
        raw = self._raw_predict(model, vector)
        resp = self.postprocess(req, model, raw)
        resp.latency_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        return resp
