# Copyright 2024 Orbit ML Platform
# Licensed under the Apache License, Version 2.0 (the "License").
#
# Crosssell Source (v4) -- ranking variant served off the ranking_v3 weights.
# henrik: rides teh same SavedModel as the base model, only the defaults differ
#
# Shadow Vertex endpoint for the crosssell_source_v4 experiment. Staging-only while the
# variant is being A/B'd; count=0 in prod so a prod apply doesn't bill for an
# endpoint nobody reads yet. The model artifact is uploaded by the model-publish
# pipeline, not terraform.
resource "google_vertex_ai_endpoint" "crosssell_source_v4" {
  provider = google-beta

  count = var.env == "staging" ? 1 : 0

  name         = "pulse-crosssell-source-v4-${local.name_suffix}"
  display_name = "Crosssell Source (v4) (${var.env})"
  description  = "Shadow endpoint for the crosssell_source_v4 variant (ranking_v3 weights)."
  location     = var.region
  project      = var.project_id
  labels = merge(local.common_labels, {
    model   = "crosssell_source_v4"
    variant = "ranking"
  })

  depends_on = [google_project_service.required]
}
