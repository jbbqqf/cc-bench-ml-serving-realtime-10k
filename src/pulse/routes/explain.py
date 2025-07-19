"""Explain endpoint: return the feature vector that fed a prediction.

This is a lightweight "what went in" view for the experimentation UI -- not a
full attribution run. We rebuild the same input vector the predictor would use
(stored online features + any request-time context overrides) and, for scalar
models, the resulting score. Ranking attributions are TODO(omar): the UI only
asks for churn explanations today.
"""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException

from ..dependencies import require_api_key
from ..features.store import FEATURE_COLUMNS
from ..logging_utils import get_logger
from ..models.predictor import Predictor
from ..schemas import ExplainResponse, PredictRequest

log = get_logger(__name__)

router = APIRouter(tags=["explain"], dependencies=[Depends(require_api_key)])


@router.post("/explain", response_model=ExplainResponse)
def explain(req: PredictRequest) -> ExplainResponse:
    """Return the model input vector (and score for scalar models) for ``req``."""
    predictor = Predictor(req.model)
    try:
        model = predictor._resolve()
        vector = predictor.preprocess(req)
    except Exception as exc:  # noqa: BLE001
        log.error("explain failed for %s: %s", req.customer_id, exc)
        raise HTTPException(status_code=503, detail="explain failed") from exc

    features = dict(zip(FEATURE_COLUMNS, vector, strict=False))

    score = None
    if not req.model.startswith("ranking"):
        # cheap: scalar models give us a single number we can surface directly.
        raw = predictor._raw_predict(model, vector)
        from .. import serving

        score = serving.to_scalar_score(raw)

    return ExplainResponse(
        customer_id=req.customer_id,
        model=req.model,
        model_version=model.version,
        features=features,
        score=score,
    )
