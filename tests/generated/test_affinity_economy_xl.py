"""Smoke tests for the Affinity Economy (xl) serving unit.

Heavy deps (pydantic / fastapi) live in the serving+dev extras and aren't
installed in the bare CI image, so we importorskip them before touching the
generated modules. Where they *are* present the asserts run for real.
"""
import pytest

pytest.importorskip("pydantic")

from pulse.models.affinity_economy_xl_predictor import AffinityEconomyXlPredictor, SERVED_BASE  # noqa: E402
from pulse.models.affinity_economy_xl_schema import AffinityEconomyXlParams  # noqa: E402


def test_affinity_economy_xl_predictor_pins_served_base():
    p = AffinityEconomyXlPredictor()
    # the variant must resolve to a real served model so feature fetch works
    assert p.model_name == SERVED_BASE
    assert SERVED_BASE in ("ranking_v3", "churn_v2")


def test_affinity_economy_xl_params_defaults():
    params = AffinityEconomyXlParams()
    assert params.variant == "affinity_economy_xl"
    assert 1 <= params.top_k <= 200
    assert params.served_base == SERVED_BASE


def test_affinity_economy_xl_router_importorskip():
    pytest.importorskip("fastapi")
    from pulse.routes.affinity_economy_xl import router, DEFAULT_TOP_K

    # router is mounted under the per-model prefix
    assert router.prefix == "/affinity_economy_xl"
    assert DEFAULT_TOP_K >= 1
