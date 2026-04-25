"""Streamlit dashboard panels for the Pulse monitoring app.

Each panel module exposes a ``render(...)`` function that draws one section of
the dashboard given an already-fetched DataFrame (panels don't query BQ
themselves -- streamlit_app.py owns the fetch + caching so a single page load
hits BigQuery once).
"""
from __future__ import annotations

from . import feature_freshness, latency, model_drift, traffic

__all__ = ["latency", "traffic", "model_drift", "feature_freshness"]
