# Copyright 2024 Orbit ML Platform
# Licensed under the Apache License, Version 2.0 (the "License").
#
# Fraud Change (v2) -- scalar variant served off the churn_v2 weights.
# owolabi: added when the experimentation UI started hitting Pulse directly
#
# Shadow Vertex endpoint for the fraud_change_v2 experiment. Staging-only while the
# variant is being A/B'd; count=0 in prod so a prod apply doesn't bill for an
# endpoint nobody reads yet. The model artifact is uploaded by the model-publish
# pipeline, not terraform.
resource "google_vertex_ai_endpoint" "fraud_change_v2" {
  provider = google-beta

  count = var.env == "staging" ? 1 : 0

  name         = "pulse-fraud-change-v2-${local.name_suffix}"
  display_name = "Fraud Change (v2) (${var.env})"
  description  = "Shadow endpoint for the fraud_change_v2 variant (churn_v2 weights)."
  location     = var.region
  project      = var.project_id
  labels = merge(local.common_labels, {
    model   = "fraud_change_v2"
    variant = "scalar"
  })

  depends_on = [google_project_service.required]
}
