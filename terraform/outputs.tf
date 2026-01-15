# Copyright 2024 Orbit ML Platform
# Licensed under the Apache License, Version 2.0 (the "License").
#
# Stack outputs -- consumed by CI (smoke tests hit service_url) and by the
# gateway terraform, which wires service_url into its backend config.

output "service_url" {
  description = "Public-facing URL of the Pulse Cloud Run service."
  value       = google_cloud_run_v2_service.pulse.uri
}

output "service_name" {
  description = "Cloud Run service name."
  value       = google_cloud_run_v2_service.pulse.name
}

output "runtime_service_account" {
  description = "Email of the SA the Pulse service runs as."
  value       = google_service_account.pulse_runtime.email
}

output "feedback_topic" {
  description = "Pub/Sub topic prediction feedback is published to."
  value       = google_pubsub_topic.feedback.id
}

output "predictions_table" {
  description = "Fully-qualified BigQuery predictions log table."
  value       = "${var.project_id}.${var.feature_dataset}.${google_bigquery_table.predictions.table_id}"
}

output "image_repo" {
  description = "Artifact Registry Docker repo for the serving image."
  value       = google_artifact_registry_repository.pulse.name
}

# Vertex endpoint only exists in staging (count-gated), so guard the lookup.
output "churn_torch_endpoint" {
  description = "Vertex AI endpoint id for the churn_torch_v1 experiment (staging only; empty otherwise)."
  value       = length(google_vertex_ai_endpoint.churn_torch) > 0 ? google_vertex_ai_endpoint.churn_torch[0].id : ""
}
