# Copyright 2024 Orbit ML Platform
# Licensed under the Apache License, Version 2.0 (the "License").
#
# Intent Treat (online) -- scalar variant served off the churn_v2 weights.
# dana: kept thin on purpose so the core predictor stays the single source of truth
#
# Shadow Vertex endpoint for the intent_treat_online experiment. Staging-only while the
# variant is being A/B'd; count=0 in prod so a prod apply doesn't bill for an
# endpoint nobody reads yet. The model artifact is uploaded by the model-publish
# pipeline, not terraform.
resource "google_vertex_ai_endpoint" "intent_treat_online" {
  provider = google-beta

  count = var.env == "staging" ? 1 : 0

  name         = "pulse-intent-treat-online-${local.name_suffix}"
  display_name = "Intent Treat (online) (${var.env})"
  description  = "Shadow endpoint for the intent_treat_online variant (churn_v2 weights)."
  location     = var.region
  project      = var.project_id
  labels = merge(local.common_labels, {
    model   = "intent_treat_online"
    variant = "scalar"
  })

  depends_on = [google_project_service.required]
}
