# Copyright 2024 Orbit ML Platform
# Licensed under the Apache License, Version 2.0 (the "License").
#
# Churn Practice (beta) -- scalar variant served off the churn_v2 weights.
# dana: shadow-served only; no prod traffic flows here yet
#
# Shadow Vertex endpoint for the churn_practice_beta experiment. Staging-only while the
# variant is being A/B'd; count=0 in prod so a prod apply doesn't bill for an
# endpoint nobody reads yet. The model artifact is uploaded by the model-publish
# pipeline, not terraform.
resource "google_vertex_ai_endpoint" "churn_practice_beta" {
  provider = google-beta

  count = var.env == "staging" ? 1 : 0

  name         = "pulse-churn-practice-beta-${local.name_suffix}"
  display_name = "Churn Practice (beta) (${var.env})"
  description  = "Shadow endpoint for the churn_practice_beta variant (churn_v2 weights)."
  location     = var.region
  project      = var.project_id
  labels = merge(local.common_labels, {
    model   = "churn_practice_beta"
    variant = "scalar"
  })

  depends_on = [google_project_service.required]
}
