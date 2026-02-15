"""Smoke tests for the Crosssell Source (v4) serving unit.

Heavy deps (pydantic / fastapi) live in the serving+dev extras and aren't
installed in the bare CI image, so we importorskip them before touching the
generated modules. Where they *are* present the asserts run for real.
"""
import pytest

pytest.importorskip("pydantic")

from pulse.models.crosssell_source_v4_predictor import CrosssellSourceV4Predictor, SERVED_BASE  # noqa: E402
from pulse.models.crosssell_source_v4_schema import CrosssellSourceV4Params  # noqa: E402


def test_crosssell_source_v4_predictor_pins_served_base():
    p = CrosssellSourceV4Predictor()
    # the variant must resolve to a real served model so feature fetch works
    assert p.model_name == SERVED_BASE
    assert SERVED_BASE in ("ranking_v3", "churn_v2")


def test_crosssell_source_v4_params_defaults():
    params = CrosssellSourceV4Params()
    assert params.variant == "crosssell_source_v4"
    assert 1 <= params.top_k <= 200
    assert params.served_base == SERVED_BASE


def test_crosssell_source_v4_router_importorskip():
    pytest.importorskip("fastapi")
    from pulse.routes.crosssell_source_v4 import router, DEFAULT_TOP_K

    # router is mounted under the per-model prefix
    assert router.prefix == "/crosssell_source_v4"
    assert DEFAULT_TOP_K >= 1
