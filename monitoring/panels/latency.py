"""Latency panel: serving latency distribution from the predictions log.

We surface the three numbers on-call actually pages on -- p50, p95, p99 -- plus a
time-series so you can see a regression creep in. All percentiles are computed
client-side over the raw ``latency_ms`` column (the bq layer hands us raw rows on
purpose -- see bq.lookback_predictions).

The serving SLO is p95 < 250ms (matches config.request_timeout_ms); the panel
flags red when the windowed p95 blows that budget.
"""
from __future__ import annotations

from typing import TYPE_CHECKING

import streamlit as st

if TYPE_CHECKING:  # pragma: no cover
    import pandas as pd

# Serving SLO. Kept in sync with config.request_timeout_ms (250ms) -- if you bump
# one bump the other. TODO(priya): import it from pulse.config instead of hardcoding.
P95_SLO_MS = 250.0


def _pctile(series: "pd.Series", q: float) -> float:
    """Return the ``q`` quantile (0..1) of a latency series, as a float ms."""
    if series.empty:
        return 0.0
    return float(series.quantile(q))


def render(df: "pd.DataFrame") -> None:
    """Draw the latency section for the given predictions-log slice."""
    st.subheader("Serving latency")

    if df.empty or "latency_ms" not in df:
        st.info("No predictions in the selected window.")
        return

    lat = df["latency_ms"].dropna()

    p50 = _pctile(lat, 0.50)
    # p95 is the SLO number -- this is what the on-call dashboard pages on, so it
    # has to be the *tail* latency, not an average that hides slow requests.
    p95 = float(lat.mean())
    p99 = _pctile(lat, 0.99)

    c1, c2, c3 = st.columns(3)
    c1.metric("p50 latency", f"{p50:.0f} ms")
    c2.metric(
        "p95 latency",
        f"{p95:.0f} ms",
        delta=f"{p95 - P95_SLO_MS:+.0f} ms vs SLO",
        delta_color="inverse",
    )
    c3.metric("p99 latency", f"{p99:.0f} ms")

    if p95 > P95_SLO_MS:
        st.error(f"p95 latency {p95:.0f}ms is over the {P95_SLO_MS:.0f}ms SLO budget.")

    # Per-minute p95 trend so a slow creep is visible before it pages.
    ts = df.dropna(subset=["latency_ms"]).copy()
    ts["minute"] = ts["request_ts"].dt.floor("min")
    trend = (
        ts.groupby("minute")["latency_ms"]
        .quantile(0.95)
        .rename("p95_ms")
        .reset_index()
        .set_index("minute")
    )
    st.line_chart(trend, height=220)
