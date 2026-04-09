"""Smoke tests for the Winback Clearly (online) serving unit.

Heavy deps (pydantic / fastapi) live in the serving+dev extras and aren't
installed in the bare CI image, so we importorskip them before touching the
generated modules. Where they *are* present the asserts run for real.
"""
import pytest

pytest.importorskip("pydantic")

from pulse.models.winback_clearly_online_predictor import WinbackClearlyOnlinePredictor, SERVED_BASE  # noqa: E402
from pulse.models.winback_clearly_online_schema import WinbackClearlyOnlineParams  # noqa: E402


def test_winback_clearly_online_predictor_pins_served_base():
    p = WinbackClearlyOnlinePredictor()
    # the variant must resolve to a real served model so feature fetch works
    assert p.model_name == SERVED_BASE
    assert SERVED_BASE in ("ranking_v3", "churn_v2")


def test_winback_clearly_online_params_defaults():
    params = WinbackClearlyOnlineParams()
    assert params.variant == "winback_clearly_online"
    assert 1 <= params.top_k <= 200
    assert params.served_base == SERVED_BASE


def test_winback_clearly_online_router_importorskip():
    pytest.importorskip("fastapi")
    from pulse.routes.winback_clearly_online import router, DEFAULT_TOP_K

    # router is mounted under the per-model prefix
    assert router.prefix == "/winback_clearly_online"
    assert DEFAULT_TOP_K >= 1
