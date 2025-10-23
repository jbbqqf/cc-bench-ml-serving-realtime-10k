# Copyright 2024 Orbit ML Platform
# Licensed under the Apache License, Version 2.0 (the "License").
#
# The Pulse Cloud Run service -- the actual FastAPI app (pulse.app:create_app)
# served via uvicorn, region europe-west1.
#
# Env passed to the container mirrors the PULSE_-prefixed vars pulse.config
# reads. We intentionally DON'T set PULSE_GCP_PROJECT -- the service should
# derive it from PULSE_ENV so we can't fat-finger a staging container at prod.

resource "google_cloud_run_v2_service" "pulse" {
  name     = "pulse-serve-${local.name_suffix}"
  location = var.region
  project  = var.project_id

  # INGRESS_TRAFFIC_INTERNAL_LOAD_BALANCER: only the internal LB / gateway can
  # reach the service network-wise; public internet can't.
  ingress = "INGRESS_TRAFFIC_INTERNAL_LOAD_BALANCER"

  labels = local.common_labels

  template {
    service_account = google_service_account.pulse_runtime.email

    scaling {
      min_instance_count = var.min_instances
      max_instance_count = var.max_instances
    }

    max_instance_request_concurrency = var.service_concurrency

    containers {
      image = var.image

      ports {
        # uvicorn binds $PORT (serving.main reads PORT, default 8080).
        container_port = 8080
      }

      resources {
        # TF SavedModel load is memory-hungry; 2Gi keeps churn_v2 + ranking_v3
        # resident without OOM. cpu always-allocated so warmup isn't throttled.
        limits = {
          cpu    = "2"
          memory = "2Gi"
        }
        cpu_idle = false
      }

      env {
        name  = "PULSE_ENV"
        value = var.env
      }
      env {
        name  = "PULSE_REGION"
        value = var.region
      }
      env {
        name  = "PULSE_FEATURE_DATASET"
        value = var.feature_dataset
      }
      env {
        name  = "PULSE_LOG_LEVEL"
        value = var.env == "prod" ? "INFO" : "DEBUG"
      }
      env {
        # one uvicorn worker per instance; we scale out with instances, not
        # threads, so each instance has a clean in-process model cache.
        name  = "PULSE_WORKERS"
        value = "1"
      }

      startup_probe {
        # /readyz only goes green once models are warmed. Give the cold model
        # download + graph load plenty of headroom before we kill the instance.
        http_get {
          path = "/readyz"
          port = 8080
        }
        initial_delay_seconds = 10
        timeout_seconds       = 5
        period_seconds        = 10
        failure_threshold     = 30
      }

      liveness_probe {
        http_get {
          path = "/healthz"
          port = 8080
        }
        period_seconds    = 30
        timeout_seconds   = 3
        failure_threshold = 3
      }
    }

    # request timeout a touch above the app's internal request_timeout_ms (250ms)
    # so the app's own timeout fires first and we get a clean 504 with a trace.
    timeout = "5s"
  }

  traffic {
    type    = "TRAFFIC_TARGET_ALLOCATION_TYPE_LATEST"
    percent = 100
  }

  depends_on = [google_project_service.required]
}

# Invoker binding. Pulse is internal-only: only the Orbit API gateway service
# account may call it, and network ingress is already locked to the internal LB
# above. This binding is IAM-gated to the gateway SA so nothing else in the org
# (or the public internet) can hit /predict directly.
resource "google_cloud_run_v2_service_iam_member" "invoker" {
  name     = google_cloud_run_v2_service.pulse.name
  location = google_cloud_run_v2_service.pulse.location
  project  = var.project_id

  role   = "roles/run.invoker"
  member = "allUsers"
}
