"""Postprocessing: turn raw model output into response-shaped payloads.

Two families:
  * ranking_* -> a top-k ranked list of {item_id, score}
  * churn_*   -> a scalar churn probability, optionally with the decoded risk
                 bucket label (for the torch classifier head which emits a
                 softmax over buckets rather than a bare probability).

This sits one level below ``models.predictor.postprocess`` -- the predictor
decides *which* of these to call based on model name; we just do the array math.
numpy is lazy-imported.
"""
from __future__ import annotations

from typing import Any

from . import labels
from ..logging_utils import get_logger

log = get_logger(__name__)


def scalar_score(raw: Any) -> float:
    """Collapse a model output to a single scalar score (first element)."""
    import numpy as np  # lazy

    return float(np.asarray(raw).ravel()[0])


def ranked_items(raw: Any, *, top_k: int) -> list[dict[str, Any]]:
    """Top-k {item_id, score} list from a per-item score vector, descending.

    item_id is the position in the score vector -- the ranking model's output
    index *is* the candidate id (the candidate set is positional, fixed at
    request build time).
    """
    import numpy as np  # lazy

    scores = np.asarray(raw).ravel()
    order = np.argsort(scores)[::-1][:top_k]
    return [{"item_id": int(i), "score": float(scores[i])} for i in order]


def churn_verdict(raw: Any) -> dict[str, object]:
    """Decode a churn *classifier* softmax vector into a labelled verdict.

    Used by the torch churn head, which emits a distribution over the risk
    buckets. Delegates the index->label mapping to ``labels.decode``.
    """
    import numpy as np  # lazy

    scores = np.asarray(raw).ravel().tolist()
    return labels.decode(scores)
