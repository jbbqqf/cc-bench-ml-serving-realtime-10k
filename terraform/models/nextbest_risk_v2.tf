# Copyright 2024 Orbit ML Platform
# Licensed under the Apache License, Version 2.0 (the "License").
#
# Nextbest Risk (v2) -- ranking variant served off the ranking_v3 weights.
# owolabi: the version pointer in the bucket decides the concrete weights
#
# Shadow Vertex endpoint for the nextbest_risk_v2 experiment. Staging-only while the
# variant is being A/B'd; count=0 in prod so a prod apply doesn't bill for an
# endpoint nobody reads yet. The model artifact is uploaded by the model-publish
# pipeline, not terraform.
resource "google_vertex_ai_endpoint" "nextbest_risk_v2" {
  provider = google-beta

  count = var.env == "staging" ? 1 : 0

  name         = "pulse-nextbest-risk-v2-${local.name_suffix}"
  display_name = "Nextbest Risk (v2) (${var.env})"
  description  = "Shadow endpoint for the nextbest_risk_v2 variant (ranking_v3 weights)."
  location     = var.region
  project      = var.project_id
  labels = merge(local.common_labels, {
    model   = "nextbest_risk_v2"
    variant = "ranking"
  })

  depends_on = [google_project_service.required]
}
