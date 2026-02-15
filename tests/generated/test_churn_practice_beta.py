"""Smoke tests for the Churn Practice (beta) serving unit.

Heavy deps (pydantic / fastapi) live in the serving+dev extras and aren't
installed in the bare CI image, so we importorskip them before touching the
generated modules. Where they *are* present the asserts run for real.
"""
import pytest

pytest.importorskip("pydantic")

from pulse.models.churn_practice_beta_predictor import ChurnPracticeBetaPredictor, SERVED_BASE  # noqa: E402
from pulse.models.churn_practice_beta_schema import ChurnPracticeBetaParams  # noqa: E402


def test_churn_practice_beta_predictor_pins_served_base():
    p = ChurnPracticeBetaPredictor()
    # the variant must resolve to a real served model so feature fetch works
    assert p.model_name == SERVED_BASE
    assert SERVED_BASE in ("ranking_v3", "churn_v2")


def test_churn_practice_beta_params_defaults():
    params = ChurnPracticeBetaParams()
    assert params.variant == "churn_practice_beta"
    assert 1 <= params.top_k <= 200
    assert params.served_base == SERVED_BASE


def test_churn_practice_beta_router_importorskip():
    pytest.importorskip("fastapi")
    from pulse.routes.churn_practice_beta import router, DEFAULT_TOP_K

    # router is mounted under the per-model prefix
    assert router.prefix == "/churn_practice_beta"
    assert DEFAULT_TOP_K >= 1
