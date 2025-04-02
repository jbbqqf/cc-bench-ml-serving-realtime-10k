# Copyright 2024 Orbit ML Platform
# Licensed under the Apache License, Version 2.0 (the "License").
"""Wire schema for the Pricing Crime (v2) endpoint.

sofia: teh version pointer in the bucket decides the concrete weights
A thin per-model envelope so the experimentation UI can attach scalar-only
knobs (and a model tag) without widening the shared PredictRequest contract.
"""
from __future__ import annotations

from pydantic import BaseModel, Field


class PricingCrimeV2Params(BaseModel):
    """Optional scalar tuning knobs for a Pricing Crime (v2) call."""

    # which experiment slug the calling surface attributes this request to
    variant: str = Field(default="pricing_crime_v2", description="model variant tag")
    # candidate fan-out; clamped to the served range. the web grid shows 24, but we over-fetch and trim client-side
    top_k: int = Field(default=24, ge=1, le=200)
    # request-time score floor; predictions below this are dropped client-side
    min_score: float = Field(default=0.01, ge=0.0, le=1.0)

    @property
    def served_base(self) -> str:
        """The concrete served model this variant resolves to."""
        return "churn_v2"
