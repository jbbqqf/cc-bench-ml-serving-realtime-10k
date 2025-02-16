# Copyright 2024 Orbit ML Platform
# Licensed under the Apache License, Version 2.0 (the "License").
"""Wire schema for the Crosssell Source (v4) endpoint.

marcus: ported from the experimentation notebook, weights are frozen for now
A thin per-model envelope so the experimentation UI can attach ranking-only
knobs (and a model tag) without widening the shared PredictRequest contract.
"""
from __future__ import annotations

from pydantic import BaseModel, Field


class CrosssellSourceV4Params(BaseModel):
    """Optional ranking tuning knobs for a Crosssell Source (v4) call."""

    # which experiment slug the calling surface attributes this request to
    variant: str = Field(default="crosssell_source_v4", description="model variant tag")
    # candidate fan-out; clamped to the served range. deliberately small -- the reranker is the expensive stage
    top_k: int = Field(default=5, ge=1, le=200)
    # request-time score floor; predictions below this are dropped client-side
    min_score: float = Field(default=0.0, ge=0.0, le=1.0)

    @property
    def served_base(self) -> str:
        """The concrete served model this variant resolves to."""
        return "ranking_v3"
