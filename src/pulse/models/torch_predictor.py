"""Torch runtime helpers for the experimental churn model (churn_torch_v1).

Only models in ``config.TORCH_MODELS`` come through here. The torch churn model
is a TorchScript module (``torch.jit.load``) that takes a [batch, feature_dim]
float tensor and returns a [batch, n_classes] logit tensor. It's gated behind
the TORCH_MODELS flag and isn't in SERVED_MODELS yet -- priya's experiment.

torch + numpy are lazy-imported; this module imports fine without the serving
extras so CI stays light.
"""
from __future__ import annotations

from typing import Any

from ..config import TORCH_MODELS
from ..logging_utils import get_logger

log = get_logger(__name__)


def is_torch_model(name: str) -> bool:
    """Whether ``name`` runs on the torch runtime rather than TF."""
    return name in TORCH_MODELS


def load_torchscript(local_dir: str, *, filename: str = "model.pt") -> Any:
    """Load a TorchScript checkpoint from a local model dir into eval mode."""
    import torch  # lazy

    path = f"{local_dir.rstrip('/')}/{filename}"
    log.info("torch.jit.load %s", path)
    module = torch.jit.load(path)
    module.eval()  # inference only; no autograd / dropout
    return module


def infer(handle: Any, vector: list[float]) -> Any:
    """Run one forward pass through a TorchScript module. Returns a numpy array.

    Wraps the call in ``torch.no_grad`` (we never backprop at serve time) and
    adds the leading batch dim, mirroring the TF path in serving.run_inference.
    """
    import numpy as np  # lazy
    import torch  # lazy

    arr = np.asarray([vector], dtype="float32")
    with torch.no_grad():
        out = handle(torch.from_numpy(arr))
    return out.numpy()


def softmax(logits: list[float]) -> list[float]:
    """Numerically-stable softmax over a 1-D logit list (pure python).

    The TorchScript module emits raw logits; for the churn classifier we want a
    probability distribution over the risk buckets, so apply softmax here before
    handing off to labels.decode.
    """
    import math

    m = max(logits)
    exps = [math.exp(x - m) for x in logits]
    total = sum(exps)
    return [e / total for e in exps]
