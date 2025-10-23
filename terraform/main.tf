# Copyright 2024 Orbit ML Platform
# Licensed under the Apache License, Version 2.0 (the "License").
#
# Provider config + the project-level wiring (enabled APIs, the runtime SA the
# Cloud Run service runs as). Resource-specific stuff lives in the per-concern
# files (cloud_run.tf, pubsub.tf, ...).

provider "google" {
  project = var.project_id
  region  = var.region
}

provider "google-beta" {
  project = var.project_id
  region  = var.region
}

locals {
  # short suffix used in resource names so staging + prod can coexist in one
  # org without name clashes. e.g. pulse-serve-staging.
  name_suffix = var.env

  # model-registry bucket follows the same gs://pulse-models-<env> layout the
  # app expects (see pulse.config.model_uri). We don't manage the bucket here --
  # it's owned by the model-publish pipeline -- but we reference the name.
  model_bucket = "pulse-models-${var.env}"

  common_labels = merge(var.labels, {
    env        = var.env
    managed_by = "terraform"
  })
}

# APIs the stack needs. disable_on_destroy=false so a `terraform destroy` of the
# stack doesn't yank APIs out from under other teams sharing the project.
resource "google_project_service" "required" {
  for_each = toset([
    "run.googleapis.com",
    "pubsub.googleapis.com",
    "aiplatform.googleapis.com",
    "artifactregistry.googleapis.com",
    "bigquery.googleapis.com",
    "iam.googleapis.com",
  ])

  project            = var.project_id
  service            = each.value
  disable_on_destroy = false
}

# Dedicated runtime SA for the Cloud Run service. Least-privilege bindings are
# attached in iam.tf (BQ feature reader + model bucket reader + pubsub publisher).
resource "google_service_account" "pulse_runtime" {
  project      = var.project_id
  account_id   = "pulse-serve-${local.name_suffix}"
  display_name = "Pulse serving runtime (${var.env})"
}
