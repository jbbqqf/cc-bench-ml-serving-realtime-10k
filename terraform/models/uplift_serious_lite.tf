# Copyright 2024 Orbit ML Platform
# Licensed under the Apache License, Version 2.0 (the "License").
#
# Uplift Serious (lite) -- scalar variant served off the churn_v2 weights.
# tomasz: rides the same SavedModel as the base model, only the defaults differ
#
# Shadow Vertex endpoint for the uplift_serious_lite experiment. Staging-only while the
# variant is being A/B'd; count=0 in prod so a prod apply doesn't bill for an
# endpoint nobody reads yet. The model artifact is uploaded by the model-publish
# pipeline, not terraform.
resource "google_vertex_ai_endpoint" "uplift_serious_lite" {
  provider = google-beta

  count = var.env == "staging" ? 1 : 0

  name         = "pulse-uplift-serious-lite-${local.name_suffix}"
  display_name = "Uplift Serious (lite) (${var.env})"
  description  = "Shadow endpoint for the uplift_serious_lite variant (churn_v2 weights)."
  location     = var.region
  project      = var.project_id
  labels = merge(local.common_labels, {
    model   = "uplift_serious_lite"
    variant = "scalar"
  })

  depends_on = [google_project_service.required]
}
