"""Smoke tests for the Intent Manager (lite) serving unit.

Heavy deps (pydantic / fastapi) live in the serving+dev extras and aren't
installed in the bare CI image, so we importorskip them before touching the
generated modules. Where they *are* present the asserts run for real.
"""
import pytest

pytest.importorskip("pydantic")

from pulse.models.intent_manager_lite_predictor import IntentManagerLitePredictor, SERVED_BASE  # noqa: E402
from pulse.models.intent_manager_lite_schema import IntentManagerLiteParams  # noqa: E402


def test_intent_manager_lite_predictor_pins_served_base():
    p = IntentManagerLitePredictor()
    # the variant must resolve to a real served model so feature fetch works
    assert p.model_name == SERVED_BASE
    assert SERVED_BASE in ("ranking_v3", "churn_v2")


def test_intent_manager_lite_params_defaults():
    params = IntentManagerLiteParams()
    assert params.variant == "intent_manager_lite"
    assert 1 <= params.top_k <= 200
    assert params.served_base == SERVED_BASE


def test_intent_manager_lite_router_importorskip():
    pytest.importorskip("fastapi")
    from pulse.routes.intent_manager_lite import router, DEFAULT_TOP_K

    # router is mounted under the per-model prefix
    assert router.prefix == "/intent_manager_lite"
    assert DEFAULT_TOP_K >= 1
