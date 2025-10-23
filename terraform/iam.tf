# Copyright 2024 Orbit ML Platform
# Licensed under the Apache License, Version 2.0 (the "License").
#
# Least-privilege IAM for the Pulse runtime service account. The SA itself is
# created in main.tf; here we grant exactly what the app touches at runtime:
#   - read the online feature store (BQ dataset orbit_feature_store)
#   - read SavedModels from the model-registry bucket
#   - publish prediction feedback events to the pubsub topic
#
# Note the run.invoker binding for callers lives in cloud_run.tf, not here --
# that's about who may *call* Pulse, this file is about what Pulse may *do*.

# --- BigQuery: feature store read ------------------------------------------ #
# jobUser at the project level so the SA can run query jobs at all...
resource "google_project_iam_member" "runtime_bq_job_user" {
  project = var.project_id
  role    = "roles/bigquery.jobUser"
  member  = "serviceAccount:${google_service_account.pulse_runtime.email}"
}

# ...and dataViewer scoped to just the feature-store dataset for the actual
# table reads. We deliberately don't grant project-wide dataViewer.
resource "google_bigquery_dataset_iam_member" "runtime_feature_reader" {
  project    = var.project_id
  dataset_id = data.google_bigquery_dataset.feature_store.dataset_id
  role       = "roles/bigquery.dataViewer"
  member     = "serviceAccount:${google_service_account.pulse_runtime.email}"
}

# Write access to the predictions log table is granted at the dataset's BQ-write
# path via the pubsub BQ subscription's own SA, not the runtime SA -- the app
# publishes to pubsub, it doesn't write BQ directly.

# --- GCS: model registry read ---------------------------------------------- #
# Read-only on the model bucket -- the app downloads SavedModels, never writes.
# Publishing new versions is the model-publish pipeline's job, different SA.
resource "google_storage_bucket_iam_member" "runtime_model_reader" {
  bucket = local.model_bucket
  role   = "roles/storage.objectViewer"
  member = "serviceAccount:${google_service_account.pulse_runtime.email}"
}

# --- Pub/Sub: feedback publish --------------------------------------------- #
resource "google_pubsub_topic_iam_member" "runtime_feedback_publisher" {
  project = var.project_id
  topic   = google_pubsub_topic.feedback.name
  role    = "roles/pubsub.publisher"
  member  = "serviceAccount:${google_service_account.pulse_runtime.email}"
}

# --- Artifact Registry: image pull ----------------------------------------- #
# Cloud Run pulls the serving image as the runtime SA, so it needs reader on the
# repo. (Push is done by the CI deploy SA, which is managed elsewhere.)
resource "google_artifact_registry_repository_iam_member" "runtime_image_reader" {
  project    = var.project_id
  location   = google_artifact_registry_repository.pulse.location
  repository = google_artifact_registry_repository.pulse.repository_id
  role       = "roles/artifactregistry.reader"
  member     = "serviceAccount:${google_service_account.pulse_runtime.email}"
}
