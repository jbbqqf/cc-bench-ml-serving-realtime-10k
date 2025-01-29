"""Micro-batching + warmup helpers for the serving path.

The HTTP layer scores a batch request item-by-item today (see routes/predict),
but the model runtimes are far happier with a real [N, feature_dim] tensor. This
module groups same-model requests into fixed-size micro-batches and runs them in
one forward pass, plus the startup warmup that primes the registry + jit caches.

Heavy deps (numpy / the runtimes) are reached only via pulse.serving, which
lazy-imports them; nothing heavy is imported at module top-level here.
"""
from __future__ import annotations

from typing import Iterable, Iterator, TypeVar

from ..config import settings
from ..logging_utils import get_logger

log = get_logger(__name__)

T = TypeVar("T")

# Largest micro-batch we hand a single forward pass. Bigger batches amortise the
# python<->runtime call overhead but cost tail latency, so we cap it. Tuned
# against the ranking model on the n2-standard-4 Cloud Run cpu profile.
MAX_MICROBATCH = 32


def chunked(items: list[T], size: int = MAX_MICROBATCH) -> Iterator[list[T]]:
    """Yield ``items`` in contiguous chunks of at most ``size``.

    The final chunk holds the remainder, so every element is yielded exactly
    once (``sum(len(c) for c in chunked(xs)) == len(xs)``).
    """
    if size <= 0:
        raise ValueError(f"chunk size must be positive, got {size}")
    for start in range(0, len(items), size):
        yield items[start : start + size]


def group_by_model(items: Iterable[tuple[str, T]]) -> dict[str, list[T]]:
    """Group ``(model_name, payload)`` pairs by model, preserving input order.

    Used to split a heterogeneous queue into per-model batches before we build
    the dense input tensors (one model = one signature = one batched call).
    """
    grouped: dict[str, list[T]] = {}
    for model_name, payload in items:
        grouped.setdefault(model_name, []).append(payload)
    return grouped


def stack(vectors: list[list[float]]):
    """Stack per-request vectors into a [N, feature_dim] float32 array.

    Lazy-imports numpy. Raises ValueError on a ragged batch (rows of differing
    width) -- that means a feature-vector bug upstream, not something to paper
    over at serve time.
    """
    import numpy as np  # lazy

    if not vectors:
        raise ValueError("cannot stack an empty batch")
    widths = {len(v) for v in vectors}
    if len(widths) != 1:
        raise ValueError(f"ragged batch, row widths={sorted(widths)}")
    return np.asarray(vectors, dtype="float32")


def warmup(names: list[str] | None = None) -> list[str]:
    """Prime the registry (and runtime jit caches) for the served models.

    Delegates loading to the registry singleton. Returns the names that loaded
    successfully; warmup is best-effort so one bad model doesn't block boot.
    """
    from .registry import registry

    targets = names or list(settings.served_models)
    loaded = registry.warm(targets)
    log.info("warmup primed %d/%d models: %s", len(loaded), len(targets), loaded)
    return loaded
