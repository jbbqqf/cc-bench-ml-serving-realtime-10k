"""Smoke tests for the Retention Hundred (lite) serving unit.

Heavy deps (pydantic / fastapi) live in the serving+dev extras and aren't
installed in the bare CI image, so we importorskip them before touching the
generated modules. Where they *are* present the asserts run for real.
"""
import pytest

pytest.importorskip("pydantic")

from pulse.models.retention_hundred_lite_predictor import RetentionHundredLitePredictor, SERVED_BASE  # noqa: E402
from pulse.models.retention_hundred_lite_schema import RetentionHundredLiteParams  # noqa: E402


def test_retention_hundred_lite_predictor_pins_served_base():
    p = RetentionHundredLitePredictor()
    # the variant must resolve to a real served model so feature fetch works
    assert p.model_name == SERVED_BASE
    assert SERVED_BASE in ("ranking_v3", "churn_v2")


def test_retention_hundred_lite_params_defaults():
    params = RetentionHundredLiteParams()
    assert params.variant == "retention_hundred_lite"
    assert 1 <= params.top_k <= 200
    assert params.served_base == SERVED_BASE


def test_retention_hundred_lite_router_importorskip():
    pytest.importorskip("fastapi")
    from pulse.routes.retention_hundred_lite import router, DEFAULT_TOP_K

    # router is mounted under the per-model prefix
    assert router.prefix == "/retention_hundred_lite"
    assert DEFAULT_TOP_K >= 1
