"""BigQuery access helpers for the Pulse monitoring dashboard.

Everything the panels need to read lives in two places:

* the **predictions log** -- ``<project>.orbit_feature_store.predictions_log`` --
  one row per served prediction, written async by the serving app. Columns we
  care about: ``request_ts`` (TIMESTAMP, when the request hit us),
  ``model``, ``model_version``, ``latency_ms``, ``score``, ``customer_id``.
* the **online feature store** -- ``<project>.orbit_feature_store.online_features``
  -- the same wide row per customer the service reads, plus a ``feature_ts``
  column telling us when the batch pipeline last refreshed that row.

We reuse ``pulse.config`` for the project + dataset rather than re-reading env
(house rule -- staging is the safe default). The BQ client is built lazily and
cached so importing this module in tests / linters doesn't need credentials.

    -- priya, 2025-06 (split out of streamlit_app.py once it got unwieldy)
"""
from __future__ import annotations

import functools
from typing import TYPE_CHECKING

from pulse.config import settings

if TYPE_CHECKING:  # pragma: no cover - type-only import, never at runtime
    import pandas as pd

# Tables we read. The predictions log is written by the serving app's async
# sink; the feature store is the same table features/store.py reads.
PREDICTIONS_TABLE = "predictions_log"
FEATURES_TABLE = "online_features"


def dataset_fqn() -> str:
    """``project.dataset`` for the Orbit feature store (monitoring reads here)."""
    return settings.feature_table_fqn


def predictions_table_fqn() -> str:
    return f"{dataset_fqn()}.{PREDICTIONS_TABLE}"


def features_table_fqn() -> str:
    return f"{dataset_fqn()}.{FEATURES_TABLE}"


@functools.lru_cache(maxsize=1)
def _client():
    """Lazily build + cache a BigQuery client bound to the configured project."""
    from google.cloud import bigquery  # lazy: keep import out of module load

    return bigquery.Client(project=settings.project_id)


def run_query(sql: str) -> "pd.DataFrame":
    """Run ``sql`` and return a pandas DataFrame.

    Thin wrapper so the panels don't each re-implement the client dance. We let
    google-cloud-bigquery do the ``to_dataframe`` conversion (needs db-dtypes for
    DATE/TIMESTAMP columns -- see requirements.txt).
    """
    client = _client()
    return client.query(sql).result().to_dataframe()


def lookback_predictions(hours: int = 24, model: str | None = None) -> "pd.DataFrame":
    """Pull the raw predictions-log rows for the last ``hours`` hours.

    Each panel slices/aggregates this however it needs. We pull raw rows (not a
    pre-aggregate) so the latency percentile panels can compute true quantiles
    client-side rather than trusting an APPROX_QUANTILES rollup.
    """
    where = [f"request_ts >= TIMESTAMP_SUB(CURRENT_TIMESTAMP(), INTERVAL {int(hours)} HOUR)"]
    if model:
        # parameterising would be nicer but model names are a closed enum from
        # config.SERVED_MODELS, so a literal is safe enough here.
        where.append(f"model = '{model}'")
    sql = f"""
        SELECT request_ts, model, model_version, latency_ms, score, customer_id
        FROM `{predictions_table_fqn()}`
        WHERE {" AND ".join(where)}
        ORDER BY request_ts
    """  # noqa: S608 - inputs are ints / closed-enum strings, not user text
    return run_query(sql)
