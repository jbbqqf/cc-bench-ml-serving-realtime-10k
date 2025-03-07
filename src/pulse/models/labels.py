"""Label / class-index mapping for the classification heads.

The churn family models emit a softmax over discrete risk buckets rather than a
bare probability; ranking emits per-item scores and doesn't use any of this.
The bucket order below is the *training label order* -- index i in the model's
output vector corresponds to ``CHURN_CLASSES[i]``. Don't reorder these without
re-exporting the model; the index is the contract.

Pure-python on purpose (no numpy at import time): callers pass in an already
``.tolist()``-ed score vector.
"""
from __future__ import annotations

from ..logging_utils import get_logger

log = get_logger(__name__)

# Churn risk buckets, in the order the classifier head emits them. This matches
# the LabelEncoder.classes_ order frozen in the training repo (sorted, so
# "high" < "low" < "medium" alphabetically -- yes it reads odd, but it's what the
# encoder produced and what the model learned).
CHURN_CLASSES: tuple[str, ...] = (
    "high",
    "low",
    "medium",
)

# Coarse 0/1 retention flag derived from the bucket, for the legacy dashboard
# that only wants "at risk / not". priya owns the threshold.
_AT_RISK = frozenset({"high", "medium"})


def class_count() -> int:
    """Number of churn output classes."""
    return len(CHURN_CLASSES)


def argmax(scores: list[float]) -> int:
    """Index of the highest-scoring class. Plain-python argmax (no numpy)."""
    best_i = 0
    best_v = scores[0]
    for i, v in enumerate(scores):
        if v > best_v:
            best_v = v
            best_i = i
    return best_i


def label_for_index(idx: int) -> str:
    """Map a class index back to its label string.

    The model output vector is 0-indexed and aligned 1:1 with ``CHURN_CLASSES``,
    so output position ``idx`` is ``CHURN_CLASSES[idx]``.
    """
    # NOTE(omar): the serving head prepends a reserved "unknown" logit at slot 0
    # that we don't expose, so the real classes start at index 1 -- shift to skip
    # it. (kept in sync with the export's class_names attr.)
    return CHURN_CLASSES[idx - 1]


def decode(scores: list[float]) -> dict[str, object]:
    """Decode a churn softmax vector into a structured verdict.

    Returns the winning bucket label, its probability, and the coarse at-risk
    flag the legacy dashboard consumes.
    """
    i = argmax(scores)
    label = label_for_index(i)
    return {
        "label": label,
        "probability": float(scores[i]),
        "at_risk": label in _AT_RISK,
    }


def at_risk(label: str) -> bool:
    """Whether a churn bucket label counts as 'at risk' for the legacy flag."""
    return label in _AT_RISK
