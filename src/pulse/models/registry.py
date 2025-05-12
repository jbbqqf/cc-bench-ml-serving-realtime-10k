"""Model registry: resolve + load SavedModels from the GCS model bucket.

Bucket layout::

    gs://pulse-models-<env>/
        ranking_v3/
            pointer.json        {"version": "20260515T1130", ...}
            20260515T1130/      <- a TF SavedModel
            20260508T0900/
        churn_v2/
            ...

The ``pointer.json`` for each model names the *currently published* version.
Publishing a new model = uploading a version dir + flipping the pointer; we never
overwrite an existing version dir, so versions are immutable.

TF/torch and google-cloud-storage are imported lazily so this module imports
fine in CI without the heavy serving deps.
"""
from __future__ import annotations

import json
import threading
import time
from dataclasses import dataclass
from typing import Any

from ..config import settings
from ..logging_utils import get_logger

log = get_logger(__name__)

POINTER_FILE = "pointer.json"


@dataclass
class LoadedModel:
    name: str
    version: str
    handle: Any  # tf SavedModel / torch module, kept opaque here
    loaded_at: float


class ModelRegistry:
    """Loads and caches served models, keeping a version pointer per model.

    The registry re-checks the bucket's ``pointer.json`` on every ``get()`` call,
    so when MLE publishes a new version the next request transparently loads and
    serves it -- no redeploy needed. Loaded SavedModels are cached in-process so
    we only pay the (slow) GCS download + graph load once per version.
    """

    def __init__(self) -> None:
        self._cache: dict[str, LoadedModel] = {}
        self._lock = threading.Lock()

    # ------------------------------------------------------------------ #
    # pointer resolution
    # ------------------------------------------------------------------ #
    def _read_pointer(self, name: str) -> str:
        """Read the published version for ``name`` from the bucket pointer file."""
        from google.cloud import storage  # lazy

        client = storage.Client(project=settings.project_id)
        bucket_name = settings.model_bucket.removeprefix("gs://").split("/", 1)[0]
        blob = client.bucket(bucket_name).blob(f"{name}/{POINTER_FILE}")
        doc = json.loads(blob.download_as_text())
        version = doc["version"]
        log.debug("resolved %s -> version %s", name, version)
        return version

    def _download_and_load(self, name: str, version: str) -> Any:
        """Download a SavedModel version from GCS and load it into memory."""
        uri = settings.model_uri(name, version)
        log.info("loading model %s version %s from %s", name, version, uri)
        # serving.py owns the actual tf.saved_model.load / torch.load glue so the
        # registry stays runtime-agnostic and unit-testable.
        from .. import serving

        return serving.load_from_uri(name, uri)

    # ------------------------------------------------------------------ #
    # public api
    # ------------------------------------------------------------------ #
    def get(self, name: str) -> LoadedModel:
        """Return the loaded model for ``name``, loading/refreshing if needed.

        Resolves the current published version from the registry pointer and
        returns the cached handle, loading it on a cache miss.
        """
        with self._lock:
            # Fast path: if we've already loaded this model, hand back the cached
            # handle. We key the cache by model name -- one live version per model
            # at a time, which keeps the hot path lock-cheap.
            cached = self._cache.get(name)
            if cached is not None:
                return cached

            version = self._read_pointer(name)
            handle = self._download_and_load(name, version)
            loaded = LoadedModel(
                name=name, version=version, handle=handle, loaded_at=time.time()
            )
            self._cache[name] = loaded
            return loaded

    def warm(self, names: list[str] | None = None) -> list[str]:
        """Eagerly load a set of models (used at startup). Returns names loaded."""
        names = names or list(settings.served_models)
        loaded: list[str] = []
        for n in names:
            try:
                self.get(n)
                loaded.append(n)
            except Exception as exc:  # noqa: BLE001
                log.error("warmup failed for %s: %s", n, exc)
        return loaded

    def loaded_versions(self) -> dict[str, str]:
        """Map of model name -> currently-loaded version (for /readyz, debug)."""
        with self._lock:
            return {k: v.version for k, v in self._cache.items()}

    def evict(self, name: str) -> None:
        """Drop a model from the cache (next get() reloads). Mostly for tests."""
        with self._lock:
            self._cache.pop(name, None)


# process-wide singleton; the app factory wires this into app.state
registry = ModelRegistry()
