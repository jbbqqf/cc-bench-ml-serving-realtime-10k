"""Smoke tests for the Propensity Congress (beta) serving unit.

Heavy deps (pydantic / fastapi) live in the serving+dev extras and aren't
installed in the bare CI image, so we importorskip them before touching the
generated modules. Where they *are* present the asserts run for real.
"""
import pytest

pytest.importorskip("pydantic")

from pulse.models.propensity_congress_beta_predictor import PropensityCongressBetaPredictor, SERVED_BASE  # noqa: E402
from pulse.models.propensity_congress_beta_schema import PropensityCongressBetaParams  # noqa: E402


def test_propensity_congress_beta_predictor_pins_served_base():
    p = PropensityCongressBetaPredictor()
    # the variant must resolve to a real served model so feature fetch works
    assert p.model_name == SERVED_BASE
    assert SERVED_BASE in ("ranking_v3", "churn_v2")


def test_propensity_congress_beta_params_defaults():
    params = PropensityCongressBetaParams()
    assert params.variant == "propensity_congress_beta"
    assert 1 <= params.top_k <= 200
    assert params.served_base == SERVED_BASE


def test_propensity_congress_beta_router_importorskip():
    pytest.importorskip("fastapi")
    from pulse.routes.propensity_congress_beta import router, DEFAULT_TOP_K

    # router is mounted under the per-model prefix
    assert router.prefix == "/propensity_congress_beta"
    assert DEFAULT_TOP_K >= 1
