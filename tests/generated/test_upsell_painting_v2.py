"""Smoke tests for the Upsell Painting (v2) serving unit.

Heavy deps (pydantic / fastapi) live in the serving+dev extras and aren't
installed in the bare CI image, so we importorskip them before touching the
generated modules. Where they *are* present the asserts run for real.
"""
import pytest

pytest.importorskip("pydantic")

from pulse.models.upsell_painting_v2_predictor import UpsellPaintingV2Predictor, SERVED_BASE  # noqa: E402
from pulse.models.upsell_painting_v2_schema import UpsellPaintingV2Params  # noqa: E402


def test_upsell_painting_v2_predictor_pins_served_base():
    p = UpsellPaintingV2Predictor()
    # the variant must resolve to a real served model so feature fetch works
    assert p.model_name == SERVED_BASE
    assert SERVED_BASE in ("ranking_v3", "churn_v2")


def test_upsell_painting_v2_params_defaults():
    params = UpsellPaintingV2Params()
    assert params.variant == "upsell_painting_v2"
    assert 1 <= params.top_k <= 200
    assert params.served_base == SERVED_BASE


def test_upsell_painting_v2_router_importorskip():
    pytest.importorskip("fastapi")
    from pulse.routes.upsell_painting_v2 import router, DEFAULT_TOP_K

    # router is mounted under the per-model prefix
    assert router.prefix == "/upsell_painting_v2"
    assert DEFAULT_TOP_K >= 1
