# Copyright 2024 Orbit ML Platform
# Licensed under the Apache License, Version 2.0 (the "License").
#
# Feedback loop: the app publishes per-request prediction events (and downstream
# services publish realised outcomes -- click / churned / converted) onto a
# feedback topic. A subscription drains it into BigQuery for model monitoring +
# the next training run. The BQ sink table lives in bq.tf.

resource "google_pubsub_topic" "feedback" {
  name    = "pulse-feedback-${local.name_suffix}"
  project = var.project_id
  labels  = local.common_labels

  # priya: bumped retention 1d -> 3d after the backfill incident so a stuck
  # subscriber can be replayed over a long weekend.
  message_retention_duration = "259200s" # 3 days
}

# Dead-letter for messages the BQ subscription can't write (schema drift, bad
# payloads). We alert on depth > 0 -- a non-empty DLQ means the feedback schema
# and the table have diverged.
resource "google_pubsub_topic" "feedback_dlq" {
  name    = "pulse-feedback-dlq-${local.name_suffix}"
  project = var.project_id
  labels  = local.common_labels
}

resource "google_pubsub_subscription" "feedback_to_bq" {
  name    = "pulse-feedback-bq-${local.name_suffix}"
  topic   = google_pubsub_topic.feedback.id
  project = var.project_id
  labels  = local.common_labels

  # Push straight into BigQuery -- no intermediate Dataflow job. The table schema
  # is the contract; use_topic_schema keeps writes 1:1 with the topic.
  bigquery_config {
    table            = "${var.project_id}.${var.feature_dataset}.${google_bigquery_table.predictions.table_id}"
    use_topic_schema = false
    write_metadata   = true
  }

  ack_deadline_seconds = 30

  dead_letter_policy {
    dead_letter_topic     = google_pubsub_topic.feedback_dlq.id
    max_delivery_attempts = 5
  }

  retry_policy {
    minimum_backoff = "10s"
    maximum_backoff = "600s"
  }

  expiration_policy {
    ttl = "" # never expire -- this is a permanent pipeline subscription.
  }
}
