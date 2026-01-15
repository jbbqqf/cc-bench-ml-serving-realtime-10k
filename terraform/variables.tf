# Copyright 2024 Orbit ML Platform
# Licensed under the Apache License, Version 2.0 (the "License").
#
# Input variables for the Pulse serving stack.
#
# Defaults match the *staging* environment so a `terraform apply` with no
# tfvars never accidentally touches prod (same safe-default philosophy as
# pulse.config -- staging is the fallback everywhere). Prod overrides live in
# env/prod.tfvars.

variable "project_id" {
  description = "GCP project to deploy into. staging -> orbit-data-staging, prod -> orbit-data-prod."
  type        = string
  default     = "orbit-data-staging"
}

variable "region" {
  description = "GCP region for all regional resources (Cloud Run, Artifact Registry, Vertex)."
  type        = string
  default     = "europe-west1"
}

variable "env" {
  description = "Deployment environment. Drives resource names + the PULSE_ENV passed to the container."
  type        = string
  default     = "staging"

  validation {
    # mirrors config._PROJECT_BY_ENV -- only these two envs exist.
    condition     = contains(["staging", "prod"], var.env)
    error_message = "env must be one of: staging, prod."
  }
}

variable "image" {
  description = "Fully-qualified container image for the Pulse service (Artifact Registry digest or tag)."
  type        = string
  # set per-deploy by CI; this default is just so `plan` works locally.
  default = "europe-west1-docker.pkg.dev/orbit-data-staging/pulse/pulse-serve:latest"
}

variable "feature_dataset" {
  description = "BigQuery dataset holding the Orbit online feature store."
  type        = string
  default     = "orbit_feature_store"
}

variable "gateway_service_account" {
  description = "Email of the API gateway service account allowed to invoke Pulse."
  type        = string
  default     = "orbit-gateway@orbit-data-staging.iam.gserviceaccount.com"
}

variable "min_instances" {
  description = "Cloud Run min scale. Keep >=1 in prod to dodge cold starts on the model load."
  type        = number
  default     = 0
}

variable "max_instances" {
  description = "Cloud Run max scale."
  type        = number
  default     = 10
}

variable "service_concurrency" {
  description = "Max concurrent requests per Cloud Run instance."
  type        = number
  default     = 32
}

variable "labels" {
  description = "Common resource labels."
  type        = map(string)
  default = {
    team    = "ml-platform"
    product = "pulse"
  }
}
