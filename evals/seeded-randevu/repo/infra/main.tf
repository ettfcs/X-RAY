terraform {
  required_version = ">= 1.5"

  required_providers {
    google = {
      source  = "hashicorp/google"
      version = "~> 5.20"
    }
  }
}

provider "google" {
  project = "randevu-pilot"
  region  = "europe-west3"
}

resource "google_service_account" "export" {
  account_id   = "randevu-export"
  display_name = "Nightly export job"
}

resource "google_storage_bucket" "exports" {
  name                        = "randevu-exports"
  location                    = "EU"
  uniform_bucket_level_access = true
  public_access_prevention    = "enforced"
}

resource "google_storage_bucket_iam_member" "export_writer" {
  bucket = google_storage_bucket.exports.name
  role   = "roles/storage.objectCreator"
  member = "serviceAccount:${google_service_account.export.email}"
}

# Runs jobs/nightly_export.py from cron; the repository is checked out at /opt/randevu.
resource "google_compute_instance" "export_vm" {
  name         = "randevu-export"
  machine_type = "n2-standard-8"
  zone         = "europe-west3-a"

  boot_disk {
    initialize_params {
      image = "debian-cloud/debian-12"
      size  = 500
      type  = "pd-ssd"
    }
  }

  network_interface {
    network = "default"
    access_config {}
  }

  service_account {
    email  = google_service_account.export.email
    scopes = ["cloud-platform"]
  }

  metadata = {
    enable-oslogin = "TRUE"
  }
}
