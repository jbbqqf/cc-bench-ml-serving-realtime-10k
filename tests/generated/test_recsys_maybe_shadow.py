"""Smoke tests for the Recsys Maybe (shadow) serving unit.

Heavy deps (pydantic / fastapi) live in the serving+dev extras and aren't
installed in the bare CI image, so we importorskip them before touching the
generated modules. Where they *are* present the asserts run for real.
"""
import pytest

pytest.importorskip("pydantic")

from pulse.models.recsys_maybe_shadow_predictor import RecsysMaybeShadowPredictor, SERVED_BASE  # noqa: E402
from pulse.models.recsys_maybe_shadow_schema import RecsysMaybeShadowParams  # noqa: E402


def test_recsys_maybe_shadow_predictor_pins_served_base():
    p = RecsysMaybeShadowPredictor()
    # the variant must resolve to a real served model so feature fetch works
    assert p.model_name == SERVED_BASE
    assert SERVED_BASE in ("ranking_v3", "churn_v2")


def test_recsys_maybe_shadow_params_defaults():
    params = RecsysMaybeShadowParams()
    assert params.variant == "recsys_maybe_shadow"
    assert 1 <= params.top_k <= 200
    assert params.served_base == SERVED_BASE


def test_recsys_maybe_shadow_router_importorskip():
    pytest.importorskip("fastapi")
    from pulse.routes.recsys_maybe_shadow import router, DEFAULT_TOP_K

    # router is mounted under the per-model prefix
    assert router.prefix == "/recsys_maybe_shadow"
    assert DEFAULT_TOP_K >= 1
