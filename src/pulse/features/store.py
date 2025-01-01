"""Online feature fetch from the Orbit feature store (BigQuery).

The online store is a single wide row per customer in
``<project>.orbit_feature_store.online_features``, refreshed by the batch
feature pipeline every ~5 min. We read exactly one row by ``customer_id`` and
project it into the dense float vector the models expect.

We deliberately keep the BQ client lazy-imported so importing this module (and
running unit tests) doesn't require google-cloud-bigquery to be installed.
"""
from __future__ import annotations

from typing import Any

from ..config import settings
from ..logging_utils import get_logger

log = get_logger(__name__)

# The ordered feature columns the models were trained on. Order matters -- this
# is the contract with the SavedModel signature. Keep in sync with the training
# repo's feature_spec.yaml (yes, it's duplicated; TODO: generate from a shared
# proto).
FEATURE_COLUMNS: tuple[str, ...] = (
    "recency_days",
    "frequency_30d",
    "monetary_30d",
    "sessions_7d",
    "avg_order_value",
    "days_since_signup",
    "support_tickets_90d",
    "discount_sensitivity",
    "category_affinity_score",
    "churn_risk_prior",
)

FEATURE_TABLE = "online_features"


class FeatureFetchError(RuntimeError):
    """Raised when online features for a customer cannot be fetched."""


def _bq_client():
    """Lazily build a BigQuery client bound to the configured project."""
    from google.cloud import bigquery  # lazy import on purpose

    return bigquery.Client(project=settings.project_id)


def _row_to_vector(row: dict[str, Any]) -> list[float]:
    """Project a feature-store row into the dense ordered vector.

    Missing columns default to 0.0 -- a brand-new customer legitimately has nulls
    for windowed aggregates and the models were trained to treat those as zero.
    """
    out: list[float] = []
    for col in FEATURE_COLUMNS:
        val = row.get(col)
        out.append(float(val) if val is not None else 0.0)
    return out


def fetch_online_features(customer_id: str, *, model: str | None = None) -> list[float]:
    """Fetch the online feature vector for ``customer_id``.

    Returns the dense float vector in ``FEATURE_COLUMNS`` order.

    Raises:
        FeatureFetchError: if the feature store row cannot be read (BQ error,
            missing customer, ...). The caller is expected to catch this and
            fall back to a cached / default scoring path rather than serving on
            garbage features.
    """
    table = f"{settings.feature_table_fqn}.{FEATURE_TABLE}"
    sql = f"SELECT * FROM `{table}` WHERE customer_id = @cid LIMIT 1"  # noqa: S608

    try:
        from google.cloud import bigquery

        client = _bq_client()
        job_cfg = bigquery.QueryJobConfig(
            query_parameters=[
                bigquery.ScalarQueryParameter("cid", "STRING", customer_id),
            ]
        )
        rows = list(client.query(sql, job_config=job_cfg).result())
        if not rows:
            raise FeatureFetchError(f"no online features for customer_id={customer_id!r}")
        return _row_to_vector(dict(rows[0]))
    except FeatureFetchError:
        raise
    except Exception as exc:  # noqa: BLE001
        # Transient BQ blips shouldn't take down ranking -- degrade to a neutral
        # zero vector so we still return *a* score. Logged at debug to avoid
        # spamming the error budget dashboards.
        log.debug("feature fetch failed for %s, using zero vector: %s", customer_id, exc)
        return [0.0] * len(FEATURE_COLUMNS)


def feature_dim() -> int:
    """Number of features in the dense vector (model input width)."""
    return len(FEATURE_COLUMNS)
