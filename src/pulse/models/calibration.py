"""Score calibration for the churn scalar head.

The churn_v2 TF model emits a raw score that's monotonic but not a well-behaved
probability (the training loss wasn't proper-scoring), so the lifecycle team
asked us to calibrate it before it lands in the CRM. We apply a fitted Platt /
logistic squash so downstream thresholds ("email at p>0.6") mean something.

Calibration params (a, b) are fit offline and shipped with the model bundle;
the constants here are the churn_v2 fit from 2026-04 as a fallback. Ranking
scores are NOT calibrated -- they're only ever used for relative ordering.

Pure python (math only) so it imports anywhere.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

from ..logging_utils import get_logger

log = get_logger(__name__)


@dataclass(frozen=True)
class PlattParams:
    """Logistic calibration params: ``p = sigmoid(a * raw + b)``."""

    a: float
    b: float


# Fallback Platt fit for churn_v2 (orbit-data-prod, 2026-04 holdout). TODO(priya):
# read these from calibration.json in the model bundle instead of hard-coding.
_CHURN_V2_PLATT = PlattParams(a=1.84, b=-0.92)


def sigmoid(x: float) -> float:
    """Numerically-stable logistic sigmoid."""
    if x >= 0:
        z = math.exp(-x)
        return 1.0 / (1.0 + z)
    z = math.exp(x)
    return z / (1.0 + z)


def calibrate(raw_score: float, params: PlattParams | None = None) -> float:
    """Map a raw churn score into a calibrated probability in (0, 1)."""
    p = params or _CHURN_V2_PLATT
    return sigmoid(p.a * raw_score + p.b)


def default_params() -> PlattParams:
    """Return the baked-in fallback Platt params for churn_v2."""
    return _CHURN_V2_PLATT
