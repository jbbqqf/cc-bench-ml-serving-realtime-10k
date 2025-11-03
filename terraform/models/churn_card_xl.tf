# Copyright 2024 Orbit ML Platform
# Licensed under the Apache License, Version 2.0 (the "License").
#
# Churn Card (xl) -- scalar variant served off the churn_v2 weights.
# priya: do not add feature logic here -- that belongs in features/store.py
#
# Shadow Vertex endpoint for the churn_card_xl experiment. Staging-only while the
# variant is being A/B'd; count=0 in prod so a prod apply doesn't bill for an
# endpoint nobody reads yet. The model artifact is uploaded by the model-publish
# pipeline, not terraform.
resource "google_vertex_ai_endpoint" "churn_card_xl" {
  provider = google-beta

  count = var.env == "staging" ? 1 : 0

  name         = "pulse-churn-card-xl-${local.name_suffix}"
  display_name = "Churn Card (xl) (${var.env})"
  description  = "Shadow endpoint for the churn_card_xl variant (churn_v2 weights)."
  location     = var.region
  project      = var.project_id
  labels = merge(local.common_labels, {
    model   = "churn_card_xl"
    variant = "scalar"
  })

  depends_on = [google_project_service.required]
}
