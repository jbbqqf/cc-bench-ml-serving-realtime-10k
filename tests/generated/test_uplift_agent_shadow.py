"""Smoke tests for the Uplift Agent (shadow) serving unit.

Heavy deps (pydantic / fastapi) live in the serving+dev extras and aren't
installed in the bare CI image, so we importorskip them before touching the
generated modules. Where they *are* present the asserts run for real.
"""
import pytest

pytest.importorskip("pydantic")

from pulse.models.uplift_agent_shadow_predictor import UpliftAgentShadowPredictor, SERVED_BASE  # noqa: E402
from pulse.models.uplift_agent_shadow_schema import UpliftAgentShadowParams  # noqa: E402


def test_uplift_agent_shadow_predictor_pins_served_base():
    p = UpliftAgentShadowPredictor()
    # the variant must resolve to a real served model so feature fetch works
    assert p.model_name == SERVED_BASE
    assert SERVED_BASE in ("ranking_v3", "churn_v2")


def test_uplift_agent_shadow_params_defaults():
    params = UpliftAgentShadowParams()
    assert params.variant == "uplift_agent_shadow"
    assert 1 <= params.top_k <= 200
    assert params.served_base == SERVED_BASE


def test_uplift_agent_shadow_router_importorskip():
    pytest.importorskip("fastapi")
    from pulse.routes.uplift_agent_shadow import router, DEFAULT_TOP_K

    # router is mounted under the per-model prefix
    assert router.prefix == "/uplift_agent_shadow"
    assert DEFAULT_TOP_K >= 1
