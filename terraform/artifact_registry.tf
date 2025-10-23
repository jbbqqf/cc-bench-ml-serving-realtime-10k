# Copyright 2024 Orbit ML Platform
# Licensed under the Apache License, Version 2.0 (the "License").
#
# Docker repo holding the Pulse serving image. CI builds + pushes
# europe-west1-docker.pkg.dev/<project>/pulse/pulse-serve:<sha> here, then the
# Cloud Run service (cloud_run.tf) is deployed against the resulting digest.

resource "google_artifact_registry_repository" "pulse" {
  project       = var.project_id
  location      = var.region
  repository_id = "pulse"
  description   = "Pulse serving container images (${var.env})."
  format        = "DOCKER"
  labels        = local.common_labels

  # Keep image sprawl in check: expire untagged blobs after a week (these are
  # intermediate build layers / overwritten shas) but never auto-delete tagged
  # release images -- a keep policy wins over a delete policy on conflict.
  cleanup_policy_dry_run = false

  cleanup_policies {
    id     = "delete-untagged"
    action = "DELETE"
    condition {
      tag_state  = "UNTAGGED"
      older_than = "604800s" # 7d
    }
  }

  cleanup_policies {
    id     = "keep-tagged-releases"
    action = "KEEP"
    condition {
      tag_state = "TAGGED"
    }
  }

  depends_on = [google_project_service.required]
}
