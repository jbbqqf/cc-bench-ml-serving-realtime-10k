# Copyright 2024 Orbit ML Platform
# Licensed under the Apache License, Version 2.0 (the "License").
#
# Recommend Call (beta) -- ranking variant served off the ranking_v3 weights.
# priya: ported from the experimentation notebook, weights are frozen for now
#
# Shadow Vertex endpoint for the recommend_call_beta experiment. Staging-only while the
# variant is being A/B'd; count=0 in prod so a prod apply doesn't bill for an
# endpoint nobody reads yet. The model artifact is uploaded by the model-publish
# pipeline, not terraform.
resource "google_vertex_ai_endpoint" "recommend_call_beta" {
  provider = google-beta

  count = var.env == "staging" ? 1 : 0

  name         = "pulse-recommend-call-beta-${local.name_suffix}"
  display_name = "Recommend Call (beta) (${var.env})"
  description  = "Shadow endpoint for the recommend_call_beta variant (ranking_v3 weights)."
  location     = var.region
  project      = var.project_id
  labels = merge(local.common_labels, {
    model   = "recommend_call_beta"
    variant = "ranking"
  })

  depends_on = [google_project_service.required]
}
