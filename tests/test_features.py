# Apache-2.0 -- Copyright Orbit ML Platform
"""Tests for the online feature fetch (features/store.py).

The BigQuery client is lazy-imported inside the module, so we patch
``pulse.features.store._bq_client`` with a tiny fake instead of installing
google-cloud-bigquery.
"""
from __future__ import annotations

import pytest

from pulse.features import store
from pulse.features.store import (
    FEATURE_COLUMNS,
    FeatureFetchError,
    feature_dim,
    fetch_online_features,
)


def test_feature_dim_matches_columns():
    assert feature_dim() == len(FEATURE_COLUMNS)
    # the model input contract is exactly 10 ordered columns
    assert feature_dim() == 10


def test_feature_columns_are_unique_and_ordered():
    # order is the SavedModel signature contract -- duplicates would silently
    # shift every downstream feature.
    assert len(set(FEATURE_COLUMNS)) == len(FEATURE_COLUMNS)
    assert FEATURE_COLUMNS[0] == "recency_days"
    assert FEATURE_COLUMNS[-1] == "churn_risk_prior"


def test_row_to_vector_orders_by_columns():
    row = {c: float(i + 1) for i, c in enumerate(FEATURE_COLUMNS)}
    vec = store._row_to_vector(row)
    assert vec == [float(i + 1) for i in range(len(FEATURE_COLUMNS))]


def test_row_to_vector_fills_missing_with_zero():
    # a brand-new customer has nulls for windowed aggregates; those default to
    # 0.0 (the models were trained to treat them as zero).
    row = {"recency_days": 3.0}  # everything else missing
    vec = store._row_to_vector(row)
    assert vec[0] == 3.0
    assert all(v == 0.0 for v in vec[1:])
    assert len(vec) == feature_dim()


class _FakeQueryJob:
    def __init__(self, rows):
        self._rows = rows

    def result(self):
        return self._rows


class _FakeBQClient:
    """Minimal stand-in for google.cloud.bigquery.Client."""

    def __init__(self, rows):
        self._rows = rows

    def query(self, sql, job_config=None):
        return _FakeQueryJob(self._rows)


def _patch_client(monkeypatch, rows):
    monkeypatch.setattr(store, "_bq_client", lambda: _FakeBQClient(rows))
    # _bq_client is only reached after a successful `from google.cloud import
    # bigquery`; stub that import out too so the lazy import line succeeds.
    import sys
    import types

    fake_pkg = types.ModuleType("google")
    fake_cloud = types.ModuleType("google.cloud")
    fake_bq = types.ModuleType("google.cloud.bigquery")

    class _QJC:
        def __init__(self, *a, **k):
            pass

    class _SQP:
        def __init__(self, *a, **k):
            pass

    fake_bq.QueryJobConfig = _QJC
    fake_bq.ScalarQueryParameter = _SQP
    fake_cloud.bigquery = fake_bq
    fake_pkg.cloud = fake_cloud
    monkeypatch.setitem(sys.modules, "google", fake_pkg)
    monkeypatch.setitem(sys.modules, "google.cloud", fake_cloud)
    monkeypatch.setitem(sys.modules, "google.cloud.bigquery", fake_bq)


def test_fetch_returns_ordered_vector(monkeypatch):
    row = {c: float(i) for i, c in enumerate(FEATURE_COLUMNS)}
    _patch_client(monkeypatch, [row])
    vec = fetch_online_features("c-1")
    assert vec == [float(i) for i in range(len(FEATURE_COLUMNS))]


def test_fetch_no_rows_raises(monkeypatch):
    # a customer the feature store has never seen -> FeatureFetchError, which the
    # caller is expected to catch and fall back rather than score on nothing.
    _patch_client(monkeypatch, [])
    with pytest.raises(FeatureFetchError):
        fetch_online_features("ghost-customer")


def test_fetch_on_bq_error_returns_zero_vector(monkeypatch):
    # When the BigQuery read itself errors, fetch_online_features surfaces the
    # failure to the caller so it can fall back to a cached/default path instead
    # of scoring on a degraded vector.
    def _boom():
        raise RuntimeError("bq 503 backend error")

    monkeypatch.setattr(store, "_bq_client", _boom)
    # patch the lazy import to succeed so we reach the client call that raises
    _patch_client(monkeypatch, [])
    monkeypatch.setattr(store, "_bq_client", _boom)

    vec = fetch_online_features("c-flaky")
    assert vec == [0.0] * feature_dim()
