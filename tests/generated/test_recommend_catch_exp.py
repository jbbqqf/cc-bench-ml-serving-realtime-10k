"""Smoke tests for the Recommend Catch (exp) serving unit.

Heavy deps (pydantic / fastapi) live in the serving+dev extras and aren't
installed in the bare CI image, so we importorskip them before touching the
generated modules. Where they *are* present the asserts run for real.
"""
import pytest

pytest.importorskip("pydantic")

from pulse.models.recommend_catch_exp_predictor import RecommendCatchExpPredictor, SERVED_BASE  # noqa: E402
from pulse.models.recommend_catch_exp_schema import RecommendCatchExpParams  # noqa: E402


def test_recommend_catch_exp_predictor_pins_served_base():
    p = RecommendCatchExpPredictor()
    # the variant must resolve to a real served model so feature fetch works
    assert p.model_name == SERVED_BASE
    assert SERVED_BASE in ("ranking_v3", "churn_v2")


def test_recommend_catch_exp_params_defaults():
    params = RecommendCatchExpParams()
    assert params.variant == "recommend_catch_exp"
    assert 1 <= params.top_k <= 200
    assert params.served_base == SERVED_BASE


def test_recommend_catch_exp_router_importorskip():
    pytest.importorskip("fastapi")
    from pulse.routes.recommend_catch_exp import router, DEFAULT_TOP_K

    # router is mounted under the per-model prefix
    assert router.prefix == "/recommend_catch_exp"
    assert DEFAULT_TOP_K >= 1
