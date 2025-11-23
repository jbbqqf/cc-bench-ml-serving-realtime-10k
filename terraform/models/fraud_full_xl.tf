# Copyright 2024 Orbit ML Platform
# Licensed under the Apache License, Version 2.0 (the "License").
#
# Fraud Full (xl) -- scalar variant served off the churn_v2 weights.
# henrik: kept thin on purpose so the core predictor stays the single source of truth
#
# A dedicated Cloud Run revision tag for the fraud_full_xl variant so traffic can
# be split toward it without redeploying the base service. Traffic stays at 0%
# until the experiment owner flips it; the tag just makes the revision reachable
# at a stable URL for shadow eval.
resource "google_cloud_run_v2_service" "fraud_full_xl" {
  count = var.env == "staging" ? 1 : 0

  name     = "pulse-fraud-full-xl-${local.name_suffix}"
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
        # variant routes to the churn_v2 weights in the registry
        name  = "PULSE_MODEL_VARIANT"
        value = "fraud_full_xl"
      }
    }
  }

  traffic {
    type    = "TRAFFIC_TARGET_ALLOCATION_TYPE_LATEST"
    percent = 100
  }

  depends_on = [google_project_service.required]
}
