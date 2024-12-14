import importlib

import pulse.config as cfg


def test_staging_is_default(monkeypatch):
    monkeypatch.delenv("PULSE_ENV", raising=False)
    monkeypatch.delenv("PULSE_GCP_PROJECT", raising=False)
    monkeypatch.delenv("PULSE_MODEL_BUCKET", raising=False)
    s = cfg.load_settings()
    assert s.env == "staging"
    assert s.project_id == "orbit-data-staging"
    assert s.model_bucket == "gs://pulse-models-staging"
    assert s.feature_dataset == "orbit_feature_store"


def test_prod_project_mapping(monkeypatch):
    monkeypatch.setenv("PULSE_ENV", "prod")
    monkeypatch.delenv("PULSE_GCP_PROJECT", raising=False)
    s = cfg.load_settings()
    assert s.is_prod
    assert s.project_id == "orbit-data-prod"
    assert s.model_bucket == "gs://pulse-models-prod"


def test_unknown_env_raises(monkeypatch):
    monkeypatch.setenv("PULSE_ENV", "qa")
    try:
        cfg.load_settings()
    except ValueError:
        return
    raise AssertionError("expected ValueError for unknown env")


def test_model_uri_layout(monkeypatch):
    monkeypatch.setenv("PULSE_ENV", "staging")
    s = cfg.load_settings()
    assert s.model_uri("ranking_v3") == "gs://pulse-models-staging/ranking_v3"
    assert (
        s.model_uri("ranking_v3", "20260515T1130")
        == "gs://pulse-models-staging/ranking_v3/20260515T1130"
    )


def test_feature_table_fqn():
    importlib.reload(cfg)
    s = cfg.load_settings()
    assert s.feature_table_fqn.endswith(".orbit_feature_store")
