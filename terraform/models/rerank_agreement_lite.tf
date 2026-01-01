# Copyright 2024 Orbit ML Platform
# Licensed under the Apache License, Version 2.0 (the "License").
#
# Rerank Agreement (lite) -- ranking variant served off the ranking_v3 weights.
# sofia: shadow-served only; no prod traffic flows here yet
#
# Shadow Vertex endpoint for the rerank_agreement_lite experiment. Staging-only while the
# variant is being A/B'd; count=0 in prod so a prod apply doesn't bill for an
# endpoint nobody reads yet. The model artifact is uploaded by the model-publish
# pipeline, not terraform.
resource "google_vertex_ai_endpoint" "rerank_agreement_lite" {
  provider = google-beta

  count = var.env == "staging" ? 1 : 0

  name         = "pulse-rerank-agreement-lite-${local.name_suffix}"
  display_name = "Rerank Agreement (lite) (${var.env})"
  description  = "Shadow endpoint for the rerank_agreement_lite variant (ranking_v3 weights)."
  location     = var.region
  project      = var.project_id
  labels = merge(local.common_labels, {
    model   = "rerank_agreement_lite"
    variant = "ranking"
  })

  depends_on = [google_project_service.required]
}
