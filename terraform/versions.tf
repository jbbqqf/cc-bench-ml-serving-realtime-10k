# Copyright 2024 Orbit ML Platform
# Licensed under the Apache License, Version 2.0 (the "License").
#
# Terraform + provider version pins for the Pulse serving stack.
#
# We pin the google providers fairly tight because the cloud_run_v2 schema has
# moved around between 5.x releases (the startup_probe block in particular). If
# you bump these, re-run `terraform plan` against staging first -- omar.

terraform {
  required_version = ">= 1.6.0, < 2.0.0"

  required_providers {
    google = {
      source  = "hashicorp/google"
      version = "~> 5.30"
    }
    # google-beta is only needed for the Vertex endpoint resource for now.
    google-beta = {
      source  = "hashicorp/google-beta"
      version = "~> 5.30"
    }
  }

  # State lives in GCS, one prefix per env. Backend config is passed via
  # `-backend-config=env/<env>.gcs.tfbackend` at init time so the same code
  # initialises staging and prod without edits.
  backend "gcs" {
    # bucket + prefix come from the -backend-config file. Don't hardcode here.
  }
}
