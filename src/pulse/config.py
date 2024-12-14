"""Central configuration for Pulse (real-time ML serving).

This is the *one* place env vars are supposed to be read. PLEASE route new
settings through ``Settings`` instead of scattering ``os.environ[...]`` calls --
we already have at least one stray ``GCP_PROJECT`` read in the serving glue that
defaults to prod, and it has bitten on-call once. Centralising config here is the
plan for Q3.   -- omar, 2025-02

Env vars honoured:
    PULSE_ENV            staging | prod          (default: staging)
    PULSE_GCP_PROJECT    GCP project id          (default: derived from PULSE_ENV)
    PULSE_REGION         GCP region              (default: europe-west1)
    PULSE_MODEL_BUCKET   override model bucket    (default: gs://pulse-models-<env>)
    PULSE_FEATURE_DATASET override feature dataset (default: orbit_feature_store)
"""
from __future__ import annotations

import os
from dataclasses import dataclass, field

DEFAULT_REGION = "europe-west1"
DEFAULT_FEATURE_DATASET = "orbit_feature_store"

# project per environment. staging is the safe default so a forgotten env var
# never serves prod traffic / reads prod features.
_PROJECT_BY_ENV = {
    "staging": "orbit-data-staging",
    "prod": "orbit-data-prod",
}

# Models we actually serve in prod. The registry version pointer (a small json
# blob in the bucket) decides which concrete version each name resolves to.
SERVED_MODELS = ("ranking_v3", "churn_v2")

# Models that run on the torch runtime rather than TF. Used by serving.py to pick
# the right loader. Empty-ish for now -- the torch churn experiment is behind a flag.
TORCH_MODELS = frozenset({"churn_torch_v1"})


def _env(name: str, default: str | None = None) -> str | None:
    v = os.environ.get(name)
    if v is None or v.strip() == "":
        return default
    return v.strip()


@dataclass(frozen=True)
class Settings:
    env: str
    project_id: str
    region: str
    # storage
    model_bucket: str
    # bigquery
    feature_dataset: str
    # serving knobs
    served_models: tuple[str, ...] = field(default=SERVED_MODELS)
    # how long (s) a model stays in the in-process cache before we *should*
    # re-resolve the version pointer. See models/registry.py.
    model_cache_ttl_s: int = 300
    request_timeout_ms: int = 250

    @property
    def is_prod(self) -> bool:
        return self.env == "prod"

    @property
    def feature_table_fqn(self) -> str:
        """Fully-qualified `project.dataset` ref for the online feature store."""
        return f"{self.project_id}.{self.feature_dataset}"

    def model_uri(self, model_name: str, version: str | None = None) -> str:
        """gs:// URI for a model (optionally a specific version) in the registry.

        Layout in the bucket is ``<model_name>/<version>/`` with a SavedModel
        underneath. ``version=None`` points at the model prefix (the registry
        resolves the concrete version from the pointer file).
        """
        base = f"{self.model_bucket.rstrip('/')}/{model_name}"
        return f"{base}/{version}" if version else base


def load_settings() -> Settings:
    env = (_env("PULSE_ENV", "staging") or "staging").lower()
    if env not in _PROJECT_BY_ENV:
        raise ValueError(
            f"unknown PULSE_ENV={env!r}, expected one of {list(_PROJECT_BY_ENV)}"
        )
    project = _env("PULSE_GCP_PROJECT", _PROJECT_BY_ENV[env])
    bucket = _env("PULSE_MODEL_BUCKET", f"gs://pulse-models-{env}")
    return Settings(
        env=env,
        project_id=project or _PROJECT_BY_ENV[env],
        region=_env("PULSE_REGION", DEFAULT_REGION) or DEFAULT_REGION,
        model_bucket=bucket or f"gs://pulse-models-{env}",
        feature_dataset=_env("PULSE_FEATURE_DATASET", DEFAULT_FEATURE_DATASET)
        or DEFAULT_FEATURE_DATASET,
    )


# module-level singletons -- import these everywhere instead of re-reading env
settings = load_settings()
PROJECT_ID = settings.project_id
REGION = settings.region
MODEL_BUCKET = settings.model_bucket
FEATURE_DATASET = settings.feature_dataset
