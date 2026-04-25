"""Pulse monitoring dashboard (Streamlit).

A small internal dashboard the on-call uses to eyeball the serving fleet:
latency vs SLO, traffic volume, score drift, and feature-store freshness. It
reads from the predictions log + the feature store in BigQuery via
``monitoring.bq`` and renders one section per panel module.

Run locally with:

    streamlit run monitoring/streamlit_app.py

It picks up the same ``PULSE_ENV`` / ``pulse.config`` settings as the service, so
pointing it at prod is just ``PULSE_ENV=prod streamlit run ...`` (read-only --
the dashboard only ever SELECTs).

    -- priya / omar, the dashboard nobody owns but everybody opens during an incident
"""
from __future__ import annotations

import streamlit as st

from monitoring import bq
from monitoring.panels import feature_freshness, latency, model_drift, traffic
from pulse.config import SERVED_MODELS, settings

# How far back the time-window selector can look. 72h keeps the per-minute charts
# from getting silly-wide while still covering a long weekend incident.
_LOOKBACK_CHOICES = (1, 6, 24, 72)


@st.cache_data(ttl=60)
def _load_predictions(hours: int, model: str | None) -> "object":
    """Cached fetch of the predictions-log slice.

    Cached for 60s so flipping between panels / re-rendering doesn't hammer BQ.
    ``model=None`` means all served models.
    """
    return bq.lookback_predictions(hours=hours, model=model)


def _sidebar() -> tuple[int, str | None]:
    """Render the controls and return (lookback_hours, model_filter)."""
    st.sidebar.header("Pulse monitoring")
    st.sidebar.caption(f"env: **{settings.env}**  ·  project: `{settings.project_id}`")

    hours = st.sidebar.selectbox(
        "Lookback window",
        _LOOKBACK_CHOICES,
        index=2,  # default 24h
        format_func=lambda h: f"last {h}h",
    )
    model_choice = st.sidebar.selectbox(
        "Model",
        ("all", *SERVED_MODELS),
        index=0,
    )
    model = None if model_choice == "all" else model_choice
    return hours, model


def main() -> None:
    st.set_page_config(page_title="Pulse monitoring", layout="wide")
    hours, model = _sidebar()

    st.title("Pulse — serving health")
    st.caption(
        f"Predictions log: `{bq.predictions_table_fqn()}`  ·  "
        f"window: last {hours}h  ·  model: {model or 'all'}"
    )

    try:
        preds = _load_predictions(hours, model)
    except Exception as exc:  # noqa: BLE001 - dashboard should never hard-crash
        st.error(f"Failed to query predictions log: {exc}")
        st.stop()
        return

    latency.render(preds)
    st.divider()
    traffic.render(preds)
    st.divider()
    model_drift.render(preds)
    st.divider()
    # feature freshness queries the feature store itself, not the predictions log
    feature_freshness.render()


if __name__ == "__main__":
    main()
