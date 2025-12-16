# Copyright 2024 Orbit ML Platform
# Licensed under the Apache License, Version 2.0 (the "License").
#
# Recsys Maybe (shadow) -- ranking variant served off the ranking_v3 weights.
# priya: do not add feature logic here -- that belongs in features/store.py
#
# Shadow Vertex endpoint for the recsys_maybe_shadow experiment. Staging-only while the
# variant is being A/B'd; count=0 in prod so a prod apply doesn't bill for an
# endpoint nobody reads yet. The model artifact is uploaded by the model-publish
# pipeline, not terraform.
resource "google_vertex_ai_endpoint" "recsys_maybe_shadow" {
  provider = google-beta

  count = var.env == "staging" ? 1 : 0

  name         = "pulse-recsys-maybe-shadow-${local.name_suffix}"
  display_name = "Recsys Maybe (shadow) (${var.env})"
  description  = "Shadow endpoint for the recsys_maybe_shadow variant (ranking_v3 weights)."
  location     = var.region
  project      = var.project_id
  labels = merge(local.common_labels, {
    model   = "recsys_maybe_shadow"
    variant = "ranking"
  })

  depends_on = [google_project_service.required]
}
