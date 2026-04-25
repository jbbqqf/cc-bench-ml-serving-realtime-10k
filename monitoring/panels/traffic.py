"""Traffic panel: request volume + per-model split from the predictions log.

Nothing clever here -- request counts bucketed per minute, plus a breakdown by
model so we can see ranking vs churn share. Useful mostly for spotting a sudden
drop (upstream caller broke) or a spike (retry storm).
"""
from __future__ import annotations

from typing import TYPE_CHECKING

import streamlit as st

if TYPE_CHECKING:  # pragma: no cover
    import pandas as pd


def render(df: "pd.DataFrame") -> None:
    """Draw the traffic section for the given predictions-log slice."""
    st.subheader("Traffic")

    if df.empty:
        st.info("No predictions in the selected window.")
        return

    total = len(df)
    window_min = _window_minutes(df)
    rpm = total / window_min if window_min else 0.0

    c1, c2 = st.columns(2)
    c1.metric("requests (window)", f"{total:,}")
    c2.metric("avg req/min", f"{rpm:.1f}")

    # per-minute volume, split by model so the area chart stacks ranking + churn.
    vol = df.copy()
    vol["minute"] = vol["request_ts"].dt.floor("min")
    by_minute = (
        vol.groupby(["minute", "model"]).size().rename("count").reset_index()
    )
    pivot = by_minute.pivot(index="minute", columns="model", values="count").fillna(0)
    st.area_chart(pivot, height=240)

    # raw per-model totals as a small table underneath the chart
    per_model = (
        df.groupby("model").size().rename("requests").reset_index().sort_values(
            "requests", ascending=False
        )
    )
    st.dataframe(per_model, hide_index=True, use_container_width=True)


def _window_minutes(df: "pd.DataFrame") -> float:
    """Span of the window in minutes, from first to last request timestamp."""
    if df.empty or "request_ts" not in df:
        return 0.0
    span = df["request_ts"].max() - df["request_ts"].min()
    return max(span.total_seconds() / 60.0, 1.0)
