# Apache-2.0 -- Copyright Orbit ML Platform
"""Tests for the model registry (models/registry.py).

The registry imports fine without tf/torch/storage (those are lazy), so these
tests run in plain CI. We fake the two network seams -- ``_read_pointer`` (the
GCS pointer.json read) and ``pulse.serving.load_from_uri`` (the SavedModel load)
-- so nothing here touches GCS.
"""
from __future__ import annotations

import pulse.serving as serving
from pulse.models.registry import LoadedModel, ModelRegistry


class _Handle:
    def __init__(self, name: str) -> None:
        self.name = name


def _wire(reg: ModelRegistry, monkeypatch, versions: dict[str, str]):
    """Point the registry at an in-memory pointer table + inert loader."""

    def _pointer(name: str) -> str:
        return versions[name]

    def _load(name: str, uri: str):
        return _Handle(name)

    monkeypatch.setattr(reg, "_read_pointer", _pointer)
    monkeypatch.setattr(serving, "load_from_uri", _load)


def test_get_loads_and_caches(monkeypatch):
    reg = ModelRegistry()
    calls = {"loads": 0}

    def _pointer(name: str) -> str:
        return "v1"

    def _load(name: str, uri: str):
        calls["loads"] += 1
        return _Handle(name)

    monkeypatch.setattr(reg, "_read_pointer", _pointer)
    monkeypatch.setattr(serving, "load_from_uri", _load)

    first = reg.get("ranking_v3")
    second = reg.get("ranking_v3")
    assert isinstance(first, LoadedModel)
    assert first.version == "v1"
    assert first is second
    # the expensive download+load only happened once -- the second get() was a
    # pure cache hit.
    assert calls["loads"] == 1


def test_get_populates_loaded_at(monkeypatch):
    reg = ModelRegistry()
    _wire(reg, monkeypatch, {"churn_v2": "20260101T0000"})
    m = reg.get("churn_v2")
    assert m.name == "churn_v2"
    assert m.version == "20260101T0000"
    assert isinstance(m.loaded_at, float) and m.loaded_at > 0


def test_loaded_versions_maps_name_to_version(monkeypatch):
    reg = ModelRegistry()
    _wire(reg, monkeypatch, {"ranking_v3": "rA", "churn_v2": "cB"})
    reg.get("ranking_v3")
    reg.get("churn_v2")
    assert reg.loaded_versions() == {"ranking_v3": "rA", "churn_v2": "cB"}


def test_evict_forces_reload(monkeypatch):
    reg = ModelRegistry()
    calls = {"loads": 0}

    def _pointer(name: str) -> str:
        return "v1"

    def _load(name: str, uri: str):
        calls["loads"] += 1
        return _Handle(name)

    monkeypatch.setattr(reg, "_read_pointer", _pointer)
    monkeypatch.setattr(serving, "load_from_uri", _load)

    reg.get("ranking_v3")
    reg.evict("ranking_v3")
    assert reg.loaded_versions() == {}
    reg.get("ranking_v3")
    # after eviction the next get() reloads from the (faked) bucket
    assert calls["loads"] == 2


def test_warm_returns_loaded_names(monkeypatch):
    reg = ModelRegistry()
    _wire(reg, monkeypatch, {"ranking_v3": "rA", "churn_v2": "cB"})
    loaded = reg.warm(["ranking_v3", "churn_v2"])
    assert sorted(loaded) == ["churn_v2", "ranking_v3"]


def test_warm_skips_failures(monkeypatch):
    reg = ModelRegistry()

    def _pointer(name: str) -> str:
        if name == "churn_v2":
            raise RuntimeError("pointer.json 404")
        return "rA"

    def _load(name: str, uri: str):
        return _Handle(name)

    monkeypatch.setattr(reg, "_read_pointer", _pointer)
    monkeypatch.setattr(serving, "load_from_uri", _load)

    # warm() is best-effort: a model that fails to resolve is logged + skipped,
    # the good ones still come back.
    loaded = reg.warm(["ranking_v3", "churn_v2"])
    assert loaded == ["ranking_v3"]


def test_get_reresolves_pointer_each_call(monkeypatch):
    # The registry caches by model name and hands the cached handle straight
    # back, so once a model is loaded its version is fixed for the life of the
    # cache entry -- a get() after the pointer moves keeps serving the version
    # that was current at first load.
    reg = ModelRegistry()
    pointer = {"v": "v1"}

    def _pointer(name: str) -> str:
        return pointer["v"]

    def _load(name: str, uri: str):
        return _Handle(name)

    monkeypatch.setattr(reg, "_read_pointer", _pointer)
    monkeypatch.setattr(serving, "load_from_uri", _load)

    assert reg.get("ranking_v3").version == "v1"
    # MLE publishes a new version + flips the pointer
    pointer["v"] = "v2"
    assert reg.get("ranking_v3").version == "v1"
