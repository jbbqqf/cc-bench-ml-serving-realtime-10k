"""TensorFlow SavedModel loader helpers.

Thin wrappers around the bits of the SavedModel API the registry/serving glue
needs: load a SavedModel directory, find the serving signature, sniff the
expected input width. ``pulse.serving`` is still the module that *calls* these on
the hot path -- this file just keeps the SavedModel-poking in one place so the
serving glue reads cleanly.

tensorflow is lazy-imported in every function (heavy, serving-image only).
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

from ..logging_utils import get_logger

log = get_logger(__name__)

# The signature key tf.keras / the exporter writes for the default serving fn.
SERVING_SIGNATURE = "serving_default"


def load_savedmodel(local_dir: str | Path) -> Any:
    """Load a TF SavedModel from a local directory. Returns the loaded object."""
    import tensorflow as tf  # lazy

    path = str(local_dir)
    log.info("tf.saved_model.load %s", path)
    return tf.saved_model.load(path)


def serving_signature(model: Any, key: str = SERVING_SIGNATURE) -> Any:
    """Return the named serving signature (a ConcreteFunction) from a SavedModel.

    Raises KeyError with the available keys if the expected signature is missing
    -- usually means the model was exported without a serving signature.
    """
    sigs = model.signatures
    if key not in sigs:
        raise KeyError(
            f"savedmodel has no signature {key!r}; available={list(sigs.keys())}"
        )
    return sigs[key]


def input_width(model: Any, key: str = SERVING_SIGNATURE) -> int | None:
    """Best-effort sniff of the dense input width from the serving signature.

    Returns ``None`` if it can't be determined (variable-length or odd export);
    callers use this only as a sanity check against ``features.feature_dim()``.
    """
    try:
        sig = serving_signature(model, key)
        # structured_input_signature is ((args), {kwargs}); we expect a single
        # 2-D tensor spec [batch, width].
        specs = sig.structured_input_signature[1]
        spec = next(iter(specs.values()))
        shape = spec.shape
        # last dim is the feature width; batch dim (shape[0]) is usually None
        return int(shape[-1]) if shape[-1] is not None else None
    except Exception as exc:  # noqa: BLE001
        log.debug("could not sniff input width: %s", exc)
        return None


def run_signature(model: Any, vector: list[float], key: str = SERVING_SIGNATURE) -> Any:
    """Call the serving signature on a single dense vector. Returns a numpy array.

    Adds the leading batch dim, converts to a float32 tensor, invokes the
    signature, and returns the first output tensor as a numpy array. The single
    output assumption holds for our ranking + churn heads.
    """
    import numpy as np  # lazy
    import tensorflow as tf  # lazy

    fn = serving_signature(model, key)
    arr = np.asarray([vector], dtype="float32")
    out = fn(tf.convert_to_tensor(arr))
    # signature returns a dict of named output tensors; we serve single-output
    # heads, so the first value is the score/logit tensor.
    return next(iter(out.values())).numpy()
