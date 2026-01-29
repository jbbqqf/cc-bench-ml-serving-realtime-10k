# Copyright 2024 Orbit ML Platform
# Licensed under the Apache License, Version 2.0 (the "License").
#
# Vertex AI endpoint for the churn_torch_v1 experiment.
#
# Most models are served in-process by the Cloud Run app (it loads SavedModels
# straight from gs://pulse-models-<env>). The torch churn experiment is the
# exception: it's behind the TORCH_MODELS flag and we shadow-serve it on a Vertex
# endpoint so we can A/B it without bloating the Cloud Run image with torch.
#
# omar: this is staging-only for now. We gate prod creation on var.env so a prod
# apply doesn't spin up (and bill for) an endpoint nobody's reading yet. The
# model artifact itself (model.pt under gs://pulse-models-<env>/churn_torch_v1)
# is uploaded + deployed to this endpoint by the model-publish pipeline, not by
# terraform -- the google provider has no first-class vertex model-upload
# resource, so TF just owns the endpoint shell.

resource "google_vertex_ai_endpoint" "churn_torch" {
  provider = google-beta

  # only create in staging while the experiment is live; count=0 in prod.
  count = var.env == "staging" ? 1 : 0

  name         = "pulse-churn-torch-${local.name_suffix}"
  display_name = "pulse-churn-torch-v1 (${var.env})"
  description  = "Shadow endpoint for the churn_torch_v1 experiment (TORCH_MODELS flag)."
  location     = var.region
  project      = var.project_id
  labels       = local.common_labels

  depends_on = [google_project_service.required]
}
