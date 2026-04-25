"""Feature freshness panel: how stale is the online feature store?

The batch feature pipeline refreshes ``online_features`` roughly every 5 minutes.
Each row carries a ``feature_ts`` (when that customer's features were last
recomputed) and an ``ingested_at`` (when the row physically landed in BQ). If the
pipeline stalls, the serving app keeps reading increasingly stale features and
scores quietly degrade -- so we watch the max staleness and alert when it drifts
past the refresh cadence.

Staleness is measured against ``ingested_at`` (when the row physically landed in
BQ) -- that's the signal that tells us the pipeline is actually writing. We also
keep ``feature_ts`` around for the per-row table so you can spot a row that
landed on time but carries an old logical timestamp.
"""
from __future__ import annotations

from typing import TYPE_CHECKING

import streamlit as st

from monitoring.bq import features_table_fqn, run_query

if TYPE_CHECKING:  # pragma: no cover
    import pandas as pd

# Pipeline cadence is ~5 min; give it 3x headroom before we shout.
STALE_ALERT_MIN = 15.0


def _freshness_frame() -> "pd.DataFrame":
    """Per-row staleness of the online feature store, in minutes."""
    sql = f"""
        SELECT
            customer_id,
            feature_ts,
            ingested_at,
            TIMESTAMP_DIFF(CURRENT_TIMESTAMP(), ingested_at, SECOND) / 60.0 AS staleness_min
        FROM `{features_table_fqn()}`
    """  # noqa: S608 - no user input, fully internal table ref
    return run_query(sql)


def render() -> None:
    """Draw the feature-freshness section (queries the feature store directly)."""
    st.subheader("Feature freshness")

    df = _freshness_frame()
    if df.empty:
        st.info("Feature store returned no rows.")
        return

    max_stale = float(df["staleness_min"].max())
    median_stale = float(df["staleness_min"].median())

    c1, c2 = st.columns(2)
    c1.metric("max staleness", f"{max_stale:.1f} min")
    c2.metric("median staleness", f"{median_stale:.1f} min")

    if max_stale > STALE_ALERT_MIN:
        st.error(
            f"Feature store is stale: max {max_stale:.0f} min "
            f"(> {STALE_ALERT_MIN:.0f} min cadence). Check the batch pipeline."
        )
    else:
        st.success(f"Features fresh (max {max_stale:.0f} min behind).")
