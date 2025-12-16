# Copyright 2024 Orbit ML Platform
# Licensed under the Apache License, Version 2.0 (the "License").
#
# Recommend Catch (exp) -- ranking variant served off the ranking_v3 weights.
# henrik: added when the experimentation UI started hitting Pulse directly
#
# Shadow Vertex endpoint for the recommend_catch_exp experiment. Staging-only while the
# variant is being A/B'd; count=0 in prod so a prod apply doesn't bill for an
# endpoint nobody reads yet. The model artifact is uploaded by the model-publish
# pipeline, not terraform.
resource "google_vertex_ai_endpoint" "recommend_catch_exp" {
  provider = google-beta

  count = var.env == "staging" ? 1 : 0

  name         = "pulse-recommend-catch-exp-${local.name_suffix}"
  display_name = "Recommend Catch (exp) (${var.env})"
  description  = "Shadow endpoint for the recommend_catch_exp variant (ranking_v3 weights)."
  location     = var.region
  project      = var.project_id
  labels = merge(local.common_labels, {
    model   = "recommend_catch_exp"
    variant = "ranking"
  })

  depends_on = [google_project_service.required]
}
