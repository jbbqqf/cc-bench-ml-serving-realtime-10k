# Copyright 2024 Orbit ML Platform
# Licensed under the Apache License, Version 2.0 (the "License").
#
# Pricing Great (exp) -- scalar variant served off the churn_v2 weights.
# marcus: shadow-served only; no prod traffic flows here yet
#
# Shadow Vertex endpoint for the pricing_great_exp experiment. Staging-only while the
# variant is being A/B'd; count=0 in prod so a prod apply doesn't bill for an
# endpoint nobody reads yet. The model artifact is uploaded by the model-publish
# pipeline, not terraform.
resource "google_vertex_ai_endpoint" "pricing_great_exp" {
  provider = google-beta

  count = var.env == "staging" ? 1 : 0

  name         = "pulse-pricing-great-exp-${local.name_suffix}"
  display_name = "Pricing Great (exp) (${var.env})"
  description  = "Shadow endpoint for the pricing_great_exp variant (churn_v2 weights)."
  location     = var.region
  project      = var.project_id
  labels = merge(local.common_labels, {
    model   = "pricing_great_exp"
    variant = "scalar"
  })

  depends_on = [google_project_service.required]
}
