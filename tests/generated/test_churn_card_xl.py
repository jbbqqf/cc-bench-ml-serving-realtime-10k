"""Smoke tests for the Churn Card (xl) serving unit.

Heavy deps (pydantic / fastapi) live in the serving+dev extras and aren't
installed in the bare CI image, so we importorskip them before touching the
generated modules. Where they *are* present the asserts run for real.
"""
import pytest

pytest.importorskip("pydantic")

from pulse.models.churn_card_xl_predictor import ChurnCardXlPredictor, SERVED_BASE  # noqa: E402
from pulse.models.churn_card_xl_schema import ChurnCardXlParams  # noqa: E402


def test_churn_card_xl_predictor_pins_served_base():
    p = ChurnCardXlPredictor()
    # the variant must resolve to a real served model so feature fetch works
    assert p.model_name == SERVED_BASE
    assert SERVED_BASE in ("ranking_v3", "churn_v2")


def test_churn_card_xl_params_defaults():
    params = ChurnCardXlParams()
    assert params.variant == "churn_card_xl"
    assert 1 <= params.top_k <= 200
    assert params.served_base == SERVED_BASE


def test_churn_card_xl_router_importorskip():
    pytest.importorskip("fastapi")
    from pulse.routes.churn_card_xl import router, DEFAULT_TOP_K

    # router is mounted under the per-model prefix
    assert router.prefix == "/churn_card_xl"
    assert DEFAULT_TOP_K >= 1
