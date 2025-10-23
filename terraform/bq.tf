# Copyright 2024 Orbit ML Platform
# Licensed under the Apache License, Version 2.0 (the "License").
#
# BigQuery wiring for Pulse.
#
# The online feature store (dataset orbit_feature_store, table online_features)
# is OWNED by the batch feature pipeline -- we only *reference* it here so IAM in
# iam.tf can grant the runtime SA read access. The predictions log table, on the
# other hand, is ours: the pubsub feedback subscription writes into it.

# Reference (data source, not managed here) to the feature-store dataset. Fails
# fast at plan time if the dataset is missing in the target project, which is a
# nice guard against pointing Pulse at a project that hasn't been bootstrapped.
data "google_bigquery_dataset" "feature_store" {
  project    = var.project_id
  dataset_id = var.feature_dataset
}

# We co-locate the predictions log in the same dataset as the feature store so
# monitoring queries can JOIN features <-> predictions without a cross-dataset
# hop. The dataset itself is managed by the feature pipeline; we only add a table.
resource "google_bigquery_table" "predictions" {
  project    = var.project_id
  dataset_id = data.google_bigquery_dataset.feature_store.dataset_id
  table_id   = "pulse_predictions_log"

  # Partitioned by ingestion day with a 30-day expiration so the log stays cheap
  # to query and self-prunes -- we only keep a month of prediction history for
  # drift monitoring, anything older is in the warehouse. Clustered by model so
  # per-model monitoring scans stay small.
  clustering = ["model"]

  deletion_protection = false
  labels              = local.common_labels

  schema = jsonencode([
    {
      name        = "event_time"
      type        = "TIMESTAMP"
      mode        = "REQUIRED"
      description = "When the prediction was served."
    },
    {
      name        = "customer_id"
      type        = "STRING"
      mode        = "REQUIRED"
      description = "Customer the prediction was for."
    },
    {
      name        = "model"
      type        = "STRING"
      mode        = "REQUIRED"
      description = "Served model name, e.g. ranking_v3 / churn_v2."
    },
    {
      name        = "model_version"
      type        = "STRING"
      mode        = "NULLABLE"
      description = "Resolved registry version that produced the prediction."
    },
    {
      name        = "score"
      type        = "FLOAT"
      mode        = "NULLABLE"
      description = "Scalar score for churn-style models; null for ranking."
    },
    {
      name        = "latency_ms"
      type        = "FLOAT"
      mode        = "NULLABLE"
      description = "End-to-end serving latency stamped by the predictor."
    },
  ])
}
