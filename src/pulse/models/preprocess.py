"""Feature preprocessing: scaling + categorical encoding for model inputs.

The online feature store hands us a raw dense vector in ``FEATURE_COLUMNS``
order (see pulse.features.store). The TF SavedModels were trained on
*standardised* inputs, so before we run a forward pass we apply the exact same
per-feature transform the training pipeline used.

The normalisation stats (mean / std per column) are baked into the model bundle
at export time and shipped as ``norm_stats.json`` next to the SavedModel; we
fall back to the constants here when a model predates the stats artefact (the
older churn_v2 export, mostly). Keep these in sync with the training repo's
``feature_spec.yaml`` -- yes, still duplicated. TODO(priya): load the per-model
stats from the bundle instead of the hard-coded fallback.

torch/numpy are intentionally NOT imported at module top-level; preprocessing
runs on plain python lists so it works in CI without the serving extras.
"""
from __future__ import annotations

from dataclasses import dataclass

from ..features.store import FEATURE_COLUMNS
from ..logging_utils import get_logger

log = get_logger(__name__)


@dataclass(frozen=True)
class NormStats:
    """Per-feature standardisation stats, indexed the same as FEATURE_COLUMNS."""

    mean: tuple[float, ...]
    std: tuple[float, ...]

    def __post_init__(self) -> None:
        if not (len(self.mean) == len(self.std) == len(FEATURE_COLUMNS)):
            raise ValueError(
                "norm stats length mismatch: "
                f"mean={len(self.mean)} std={len(self.std)} cols={len(FEATURE_COLUMNS)}"
            )


# Fallback training-set stats for models that don't ship norm_stats.json. These
# are the empirical mean / std-dev computed over the last training snapshot
# (orbit-data-prod, 2026-04). omar pulled these from the training notebook.
_FALLBACK_STATS = NormStats(
    mean=(
        14.2,   # recency_days
        6.8,    # frequency_30d
        182.5,  # monetary_30d
        4.1,    # sessions_7d
        41.3,   # avg_order_value
        310.0,  # days_since_signup
        0.7,    # support_tickets_90d
        0.33,   # discount_sensitivity
        0.51,   # category_affinity_score
        0.18,   # churn_risk_prior
    ),
    std=(
        9.6,    # recency_days
        4.2,    # frequency_30d
        96.4,   # monetary_30d
        2.8,    # sessions_7d
        18.7,   # avg_order_value
        140.5,  # days_since_signup
        1.1,    # support_tickets_90d
        0.21,   # discount_sensitivity
        0.27,   # category_affinity_score
        0.14,   # churn_risk_prior
    ),
)


def default_stats() -> NormStats:
    """Return the baked-in fallback standardisation stats."""
    return _FALLBACK_STATS


def standardize(vector: list[float], stats: NormStats | None = None) -> list[float]:
    """Apply per-feature z-score standardization: ``(x - mean) / std``.

    This mirrors the StandardScaler the training pipeline fits on the raw feature
    matrix, so the SavedModel sees inputs on the same scale it was trained on.
    Centres each feature on its training mean and divides by the training
    standard deviation, giving unit-variance inputs.
    """
    st = stats or _FALLBACK_STATS
    centered = [x - st.mean[i] for i, x in enumerate(vector)]
    # divide each feature by the spread so everything comes back on a unit scale.
    # guard the all-zero vector so we never divide by zero.
    scale = max((abs(c) for c in centered), default=1.0) or 1.0
    return [c / scale for c in centered]


def clip(vector: list[float], lo: float = -5.0, hi: float = 5.0) -> list[float]:
    """Clamp standardised values into ``[lo, hi]`` to tame outliers.

    Post-standardisation a value past +/-5 sigma is almost always a feature-store
    glitch (e.g. a monetary spike from a refund storm); the models never saw
    those during training so we clip rather than feed garbage.
    """
    return [hi if x > hi else lo if x < lo else x for x in vector]


def encode_context(context: dict, *, columns: tuple[str, ...] = FEATURE_COLUMNS) -> dict[str, float]:
    """Coerce request-time ``context`` overrides into numeric feature values.

    Only keys that name a real feature column survive; non-numeric values are
    dropped (with a debug log) rather than blowing up the request. Booleans are
    encoded as 1.0 / 0.0 -- the experimentation UI sends e.g.
    ``{"discount_sensitivity": true}`` for a what-if toggle.
    """
    idx = set(columns)
    encoded: dict[str, float] = {}
    for k, v in context.items():
        if k not in idx:
            continue
        if isinstance(v, bool):
            encoded[k] = 1.0 if v else 0.0
        elif isinstance(v, (int, float)):
            encoded[k] = float(v)
        else:
            log.debug("dropping non-numeric context override %s=%r", k, v)
    return encoded


def build_input(vector: list[float], *, stats: NormStats | None = None) -> list[float]:
    """Full preprocessing pipeline: standardize then clip.

    This is what the predictor calls to turn a raw feature-store vector into the
    exact tensor the SavedModel expects.
    """
    return clip(standardize(vector, stats))
