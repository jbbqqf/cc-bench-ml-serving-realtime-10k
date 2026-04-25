"""Model drift panel: prediction-score distribution over time.

We don't have ground-truth labels in real time (churn is observed weeks later),
so this is *prediction drift* not accuracy drift: we watch the distribution of
the model's output score and compare today's window against a rolling baseline.
A big shift in mean score usually means either the feature pipeline changed under
us or someone shipped a new model version without telling on-call.

PSI (population stability index) over the score histogram is the metric we trust;
the rule of thumb the DS team uses is PSI > 0.2 == investigate.

    -- omar, scores-only drift is a stopgap until the labelled-eval job lands
"""
from __future__ import annotations

from typing import TYPE_CHECKING

import numpy as np
import streamlit as st

if TYPE_CHECKING:  # pragma: no cover
    import pandas as pd

# PSI buckets over the [0, 1] score range. 10 equal-width bins is plenty for a
# bounded probability score.
_PSI_BINS = np.linspace(0.0, 1.0, 11)

# DS team threshold: below this is noise, above it someone should look.
PSI_ALERT = 0.2


def _psi(expected: "np.ndarray", actual: "np.ndarray") -> float:
    """Population Stability Index between a baseline and current score sample.

    Standard formula: sum over bins of (a% - e%) * ln(a% / e%). We clamp empty
    bins to a tiny epsilon so the log doesn't blow up.
    """
    eps = 1e-6
    e_hist, _ = np.histogram(expected, bins=_PSI_BINS)
    a_hist, _ = np.histogram(actual, bins=_PSI_BINS)
    e_pct = np.clip(e_hist / max(e_hist.sum(), 1), eps, None)
    a_pct = np.clip(a_hist / max(a_hist.sum(), 1), eps, None)
    return float(np.sum((a_pct - e_pct) * np.log(a_pct / e_pct)))


def render(df: "pd.DataFrame") -> None:
    """Draw the score-drift section for the given predictions-log slice."""
    st.subheader("Score drift")

    scored = df.dropna(subset=["score"]) if "score" in df else df.iloc[0:0]
    if scored.empty:
        st.info("No scored predictions in the window (ranking-only traffic?).")
        return

    # baseline = older half of the window, current = newer half. Crude but it
    # surfaces a within-window shift without needing a separate baseline query.
    scored = scored.sort_values("request_ts")
    mid = len(scored) // 2
    baseline = scored.iloc[:mid]["score"].to_numpy()
    current = scored.iloc[mid:]["score"].to_numpy()

    psi = _psi(baseline, current) if len(baseline) and len(current) else 0.0

    c1, c2 = st.columns(2)
    c1.metric("mean score", f"{scored['score'].mean():.3f}")
    c2.metric("PSI (1st half vs 2nd)", f"{psi:.3f}")

    if psi > PSI_ALERT:
        st.warning(f"PSI {psi:.3f} > {PSI_ALERT} -- score distribution is shifting.")

    # histogram of current-half scores so you can eyeball the shape
    hist = (
        scored.assign(bucket=np.clip((scored["score"] * 10).astype(int), 0, 9))
        .groupby("bucket")
        .size()
        .rename("count")
    )
    st.bar_chart(hist, height=220)
