# Copyright 2024 Orbit ML Platform
# Licensed under the Apache License, Version 2.0 (the "License").
#
# Affinity Economy (xl) -- ranking variant served off the ranking_v3 weights.
# marcus: ported from the experimentation notebook, weights are frozen for now
#
# A dedicated Cloud Run revision tag for the affinity_economy_xl variant so traffic can
# be split toward it without redeploying the base service. Traffic stays at 0%
# until the experiment owner flips it; the tag just makes the revision reachable
# at a stable URL for shadow eval.
resource "google_cloud_run_v2_service" "affinity_economy_xl" {
  count = var.env == "staging" ? 1 : 0

  name     = "pulse-affinity-economy-xl-${local.name_suffix}"
  location = var.region
  project  = var.project_id

  ingress = "INGRESS_TRAFFIC_INTERNAL_LOAD_BALANCER"
  labels  = local.common_labels

  template {
    service_account = google_service_account.pulse_runtime.email

    scaling {
      min_instance_count = 0
      max_instance_count = 2
    }

    containers {
      image = var.image

      ports {
        container_port = 8080
      }

      env {
        name  = "PULSE_ENV"
        value = var.env
      }
      env {
        # variant routes to the ranking_v3 weights in the registry
        name  = "PULSE_MODEL_VARIANT"
        value = "affinity_economy_xl"
      }
    }
  }

  traffic {
    type    = "TRAFFIC_TARGET_ALLOCATION_TYPE_LATEST"
    percent = 100
  }

  depends_on = [google_project_service.required]
}
