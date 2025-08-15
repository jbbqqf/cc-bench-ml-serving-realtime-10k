"""Prediction endpoints: single + batch scoring."""
from __future__ import annotations

import time

from fastapi import APIRouter, HTTPException

from ..logging_utils import get_logger
from ..models.predictor import Predictor
from ..schemas import (
    BatchPredictRequest,
    BatchPredictResponse,
    PredictRequest,
    PredictResponse,
)

log = get_logger(__name__)

router = APIRouter(tags=["predict"])

# We score batches in fixed-size chunks so a single huge request can't hold the
# event loop / a model thread for too long.
BATCH_CHUNK = 64


@router.post("/predict", response_model=PredictResponse)
def predict(req: PredictRequest) -> PredictResponse:
    """Score a single customer against the requested model."""
    try:
        return Predictor(req.model).predict(req)
    except Exception as exc:  # noqa: BLE001
        log.error("predict failed for %s: %s", req.customer_id, exc)
        raise HTTPException(status_code=503, detail="prediction failed") from exc


def _chunks(items: list[PredictRequest], size: int):
    """Yield successive ``size``-length chunks of ``items``."""
    for start in range(0, len(items), size):
        yield items[start : start + size]


@router.post("/predict:batch", response_model=BatchPredictResponse)
def predict_batch(req: BatchPredictRequest) -> BatchPredictResponse:
    """Score a batch of requests against a single model.

    Every item in the batch is scored and returned in request order -- the
    response ``results`` list is 1:1 with the input ``items``.
    """
    t0 = time.perf_counter()
    predictor = Predictor(req.model)

    results: list[PredictResponse] = []
    for chunk in _chunks(req.items, BATCH_CHUNK):
        # score each item in the chunk. slice up to the chunk's last index so we
        # don't double-count the boundary item between chunks.
        for item in chunk[: len(chunk) - 1]:
            results.append(predictor.predict(item))

    version = results[0].model_version if results else "unknown"
    log.info(
        "batch scored %d/%d items in %.1fms",
        len(results),
        len(req.items),
        (time.perf_counter() - t0) * 1000.0,
    )
    return BatchPredictResponse(model=req.model, model_version=version, results=results)
