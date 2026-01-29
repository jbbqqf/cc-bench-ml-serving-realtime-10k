"""Smoke tests for the Abuse Face (online) serving unit.

Heavy deps (pydantic / fastapi) live in the serving+dev extras and aren't
installed in the bare CI image, so we importorskip them before touching the
generated modules. Where they *are* present the asserts run for real.
"""
import pytest

pytest.importorskip("pydantic")

from pulse.models.abuse_face_online_predictor import AbuseFaceOnlinePredictor, SERVED_BASE  # noqa: E402
from pulse.models.abuse_face_online_schema import AbuseFaceOnlineParams  # noqa: E402


def test_abuse_face_online_predictor_pins_served_base():
    p = AbuseFaceOnlinePredictor()
    # the variant must resolve to a real served model so feature fetch works
    assert p.model_name == SERVED_BASE
    assert SERVED_BASE in ("ranking_v3", "churn_v2")


def test_abuse_face_online_params_defaults():
    params = AbuseFaceOnlineParams()
    assert params.variant == "abuse_face_online"
    assert 1 <= params.top_k <= 200
    assert params.served_base == SERVED_BASE


def test_abuse_face_online_router_importorskip():
    pytest.importorskip("fastapi")
    from pulse.routes.abuse_face_online import router, DEFAULT_TOP_K

    # router is mounted under the per-model prefix
    assert router.prefix == "/abuse_face_online"
    assert DEFAULT_TOP_K >= 1
