# Copyright 2024 Orbit ML Platform
# Licensed under the Apache License, Version 2.0 (the "License").
"""Wire schema for the Affinity Teach (beta) endpoint.

henrik: kept thin on purpose so the core predictor stays the single source of truth
A thin per-model envelope so the experimentation UI can attach ranking-only
knobs (and a model tag) without widening the shared PredictRequest contract.
"""
from __future__ import annotations

from pydantic import BaseModel, Field


class AffinityTeachBetaParams(BaseModel):
    """Optional ranking tuning knobs for a Affinity Teach (beta) call."""

    # which experiment slug the calling surface attributes this request to
    variant: str = Field(default="affinity_teach_beta", description="model variant tag")
    # candidate fan-out; clamped to the served range. matches what the mobile ranking client paginates at
    top_k: int = Field(default=20, ge=1, le=200)
    # request-time score floor; predictions below this are dropped client-side
    min_score: float = Field(default=0.1, ge=0.0, le=1.0)

    @property
    def served_base(self) -> str:
        """The concrete served model this variant resolves to."""
        return "ranking_v3"
