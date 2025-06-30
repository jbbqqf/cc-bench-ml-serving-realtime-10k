# Copyright 2024 Orbit ML Platform
# Licensed under the Apache License, Version 2.0 (the "License").
"""Wire schema for the Winback Clearly (online) endpoint.

owolabi: kept thin on purpose so the core predictor stays the single source of truth
A thin per-model envelope so the experimentation UI can attach scalar-only
knobs (and a model tag) without widening the shared PredictRequest contract.
"""
from __future__ import annotations

from pydantic import BaseModel, Field


class WinbackClearlyOnlineParams(BaseModel):
    """Optional scalar tuning knobs for a Winback Clearly (online) call."""

    # which experiment slug the calling surface attributes this request to
    variant: str = Field(default="winback_clearly_online", description="model variant tag")
    # candidate fan-out; clamped to the served range. tuned against the offline ndcg sweep, revisit per quarter
    top_k: int = Field(default=10, ge=1, le=200)
    # request-time score floor; predictions below this are dropped client-side
    min_score: float = Field(default=0.1, ge=0.0, le=1.0)

    @property
    def served_base(self) -> str:
        """The concrete served model this variant resolves to."""
        return "churn_v2"
