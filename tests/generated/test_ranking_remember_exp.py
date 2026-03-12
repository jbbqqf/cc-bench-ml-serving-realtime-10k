"""Smoke tests for the Ranking Remember (exp) serving unit.

Heavy deps (pydantic / fastapi) live in the serving+dev extras and aren't
installed in the bare CI image, so we importorskip them before touching the
generated modules. Where they *are* present the asserts run for real.
"""
import pytest

pytest.importorskip("pydantic")

from pulse.models.ranking_remember_exp_predictor import RankingRememberExpPredictor, SERVED_BASE  # noqa: E402
from pulse.models.ranking_remember_exp_schema import RankingRememberExpParams  # noqa: E402


def test_ranking_remember_exp_predictor_pins_served_base():
    p = RankingRememberExpPredictor()
    # the variant must resolve to a real served model so feature fetch works
    assert p.model_name == SERVED_BASE
    assert SERVED_BASE in ("ranking_v3", "churn_v2")


def test_ranking_remember_exp_params_defaults():
    params = RankingRememberExpParams()
    assert params.variant == "ranking_remember_exp"
    assert 1 <= params.top_k <= 200
    assert params.served_base == SERVED_BASE


def test_ranking_remember_exp_router_importorskip():
    pytest.importorskip("fastapi")
    from pulse.routes.ranking_remember_exp import router, DEFAULT_TOP_K

    # router is mounted under the per-model prefix
    assert router.prefix == "/ranking_remember_exp"
    assert DEFAULT_TOP_K >= 1
