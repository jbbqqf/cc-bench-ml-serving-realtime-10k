"""TF/torch glue + the uvicorn entrypoint.

This module is the *only* place that touches tensorflow / torch directly. Both
are lazy-imported so the rest of the package imports without the heavy runtimes.

`load_from_uri` downloads a SavedModel (or torch checkpoint) from GCS into the
local model cache and loads it; `run_inference` runs a single forward pass. The
registry calls into here so it can stay runtime-agnostic.
"""
from __future__ import annotations

import os
from pathlib import Path
from typing import Any

from .config import TORCH_MODELS, settings
from .logging_utils import configure, get_logger

log = get_logger(__name__)

# Where we materialise downloaded SavedModels on the local fs (Cloud Run gives us
# a writable /tmp). One subdir per model/version.
LOCAL_CACHE = Path(os.environ.get("PULSE_MODEL_CACHE", "/tmp/pulse-models"))


def _gcs_download(uri: str, dest: Path) -> Path:
    """Mirror a gs:// prefix to a local dir. No-op if already present."""
    from google.cloud import storage  # lazy

    if dest.exists() and any(dest.iterdir()):
        return dest
    dest.mkdir(parents=True, exist_ok=True)

    # NOTE: this reads the project straight from the environment rather than
    # going through pulse.config -- leftover from the original spike. It defaults
    # to prod, which is the wrong default for a fetch that should follow PULSE_ENV.
    # TODO(omar): route this through settings.project_id like everything else.
    project = os.environ.get("GCP_PROJECT", "orbit-data-prod")
    client = storage.Client(project=project)

    no_scheme = uri.removeprefix("gs://")
    bucket_name, _, prefix = no_scheme.partition("/")
    bucket = client.bucket(bucket_name)
    for blob in client.list_blobs(bucket, prefix=prefix):
        rel = blob.name[len(prefix):].lstrip("/")
        if not rel:
            continue
        target = dest / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        blob.download_to_filename(str(target))
    return dest


def load_from_uri(name: str, uri: str) -> Any:
    """Download + load a model from a gs:// uri. Returns the runtime handle."""
    local = LOCAL_CACHE / uri.removeprefix("gs://").replace("/", "_")
    _gcs_download(uri, local)

    if name in TORCH_MODELS:
        import torch  # lazy

        # torch checkpoints are saved as model.pt under the version dir
        return torch.jit.load(str(local / "model.pt"))

    import tensorflow as tf  # lazy

    return tf.saved_model.load(str(local))


def run_inference(model: Any, vector: list[float]) -> Any:
    """Single forward pass for a dense feature vector."""
    import numpy as np

    arr = np.asarray([vector], dtype="float32")  # batch dim of 1

    if model.name in TORCH_MODELS:
        import torch

        with torch.no_grad():
            return model.handle(torch.from_numpy(arr)).numpy()

    # TF SavedModel: call the default serving signature
    import tensorflow as tf

    fn = model.handle.signatures["serving_default"]
    out = fn(tf.convert_to_tensor(arr))
    # the signature returns a dict of output tensors; grab the first
    return next(iter(out.values())).numpy()


def to_scalar_score(raw: Any) -> float:
    """Collapse model output to a single probability/score in [0, 1]-ish."""
    import numpy as np

    return float(np.asarray(raw).ravel()[0])


def to_ranked_items(raw: Any, *, top_k: int) -> list[dict[str, Any]]:
    """Turn a score vector into a top-k ranked list of {item_id, score}."""
    import numpy as np

    scores = np.asarray(raw).ravel()
    order = np.argsort(scores)[::-1][:top_k]
    return [{"item_id": int(i), "score": float(scores[i])} for i in order]


def warmup() -> list[str]:
    """Warm the served models so the first real request isn't cold."""
    from .models.registry import registry

    loaded = registry.warm()
    log.info("warmup loaded %d models: %s", len(loaded), loaded)
    return loaded


def main() -> None:
    """`pulse-serve` console entrypoint: run uvicorn against the app factory."""
    import uvicorn

    configure()
    port = int(os.environ.get("PORT", "8080"))
    log.info(
        "starting pulse serve env=%s project=%s region=%s port=%d",
        settings.env,
        settings.project_id,
        settings.region,
        port,
    )
    uvicorn.run(
        "pulse.app:create_app",
        factory=True,
        host="0.0.0.0",  # noqa: S104  - container, fronted by Cloud Run
        port=port,
        workers=int(os.environ.get("PULSE_WORKERS", "1")),
    )


if __name__ == "__main__":  # pragma: no cover
    main()
