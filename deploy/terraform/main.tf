terraform {
  required_version = ">= 1.5"
  required_providers {
    google = {
      source  = "hashicorp/google"
      version = ">= 6.12, < 7.0"
    }
  }
}

provider "google" {
  project = var.project_id
  region  = var.region
}

resource "google_artifact_registry_repository" "kol" {
  location      = "us-east4"
  repository_id = var.repository_id
  description   = "Private Docker images for CAR-T KOL Navigator"
  format        = "DOCKER"
}

resource "google_service_account" "runner" {
  account_id   = "kol-navigator-run"
  display_name = "CAR-T KOL Navigator Runner"
}

resource "google_secret_manager_secret" "app_password" {
  secret_id = "${var.service_name}-password"
  replication {
    auto {}
  }
}

resource "google_secret_manager_secret_version" "app_password" {
  secret      = google_secret_manager_secret.app_password.id
  secret_data = var.app_password
}

resource "google_secret_manager_secret_iam_member" "runner_password" {
  secret_id = google_secret_manager_secret.app_password.secret_id
  role      = "roles/secretmanager.secretAccessor"
  member    = "serviceAccount:${google_service_account.runner.email}"
}

resource "google_artifact_registry_repository_iam_member" "runner_reader" {
  location   = google_artifact_registry_repository.kol.location
  repository = google_artifact_registry_repository.kol.repository_id
  role       = "roles/artifactregistry.reader"
  member     = "serviceAccount:${google_service_account.runner.email}"
}

resource "google_compute_firewall" "kol_http" {
  count   = var.deploy_service ? 1 : 0
  name    = "${var.service_name}-allow-http"
  network = "default"

  allow {
    protocol = "tcp"
    ports    = ["80"]
  }

  # Google Cloud Load Balancer and health check ranges
  source_ranges = ["130.211.0.0/22", "35.191.0.0/16"]
  target_tags   = [var.service_name]
}

resource "google_compute_router" "nat_router" {
  count   = var.deploy_service ? 1 : 0
  name    = "${var.service_name}-router"
  region  = var.region
  network = "default"
}

resource "google_compute_router_nat" "nat" {
  count                              = var.deploy_service ? 1 : 0
  name                               = "${var.service_name}-nat"
  router                             = google_compute_router.nat_router[0].name
  region                             = var.region
  nat_ip_allocate_option             = "AUTO_ONLY"
  source_subnetwork_ip_ranges_to_nat = "ALL_SUBNETWORKS_ALL_IP_RANGES"
}

resource "google_compute_instance" "gpu_vm" {
  count        = var.deploy_service ? 1 : 0
  name         = var.service_name
  machine_type = "g2-standard-4"
  zone         = var.zone
  tags         = [var.service_name]

  scheduling {
    on_host_maintenance = "TERMINATE"
    automatic_restart   = true
  }

  boot_disk {
    initialize_params {
      image = "ubuntu-os-cloud/ubuntu-2204-lts"
      size  = 60
      type  = "pd-balanced"
    }
  }

  network_interface {
    network = "default"
  }

  service_account {
    email  = google_service_account.runner.email
    scopes = ["cloud-platform"]
  }

  metadata_startup_script = <<-EOF
    #!/usr/bin/env bash
    set -euo pipefail
    exec > >(tee -a /var/log/kol-startup.log) 2>&1

    export DEBIAN_FRONTEND=noninteractive

    if ! command -v docker >/dev/null 2>&1; then
      apt-get update
      apt-get install -y ca-certificates curl gnupg jq docker.io
      systemctl enable --now docker
    fi

    if ! command -v nvidia-smi >/dev/null 2>&1 || ! nvidia-smi >/dev/null 2>&1; then
      apt-get update
      apt-get install -y nvidia-headless-550-server nvidia-utils-550-server
      modprobe nvidia || true
    fi

    if ! dpkg -s nvidia-container-toolkit >/dev/null 2>&1; then
      curl -fsSL https://nvidia.github.io/libnvidia-container/gpgkey | gpg --dearmor --yes -o /usr/share/keyrings/nvidia-container-toolkit-keyring.gpg
      curl -s -L https://nvidia.github.io/libnvidia-container/stable/deb/nvidia-container-toolkit.list | \
        sed 's#deb https://#deb [signed-by=/usr/share/keyrings/nvidia-container-toolkit-keyring.gpg] https://#g' | \
        tee /etc/apt/sources.list.d/nvidia-container-toolkit.list
      apt-get update
      apt-get install -y nvidia-container-toolkit
      nvidia-ctk runtime configure --runtime=docker
      systemctl restart docker
    fi

    TOKEN=$(curl -fsS -H "Metadata-Flavor: Google" \
      "http://metadata.google.internal/computeMetadata/v1/instance/service-accounts/default/token" | jq -r .access_token)

    APP_PASSWORD=$(curl -fsS -H "Authorization: Bearer $TOKEN" \
      "https://secretmanager.googleapis.com/v1/projects/${var.project_id}/secrets/${google_secret_manager_secret.app_password.secret_id}/versions/latest:access" | \
      jq -r .payload.data | base64 -d)

    echo "$TOKEN" | docker login -u oauth2accesstoken --password-stdin "https://us-east4-docker.pkg.dev"
    docker pull "${var.image}"

    docker rm -f kol-navigator >/dev/null 2>&1 || true
    docker run -d --restart unless-stopped --name kol-navigator --gpus all \
      -p 80:8080 \
      -e PORT=8080 \
      -e KOL_AGENT_USER="${var.app_user}" \
      -e KOL_AGENT_PASSWORD="$APP_PASSWORD" \
      "${var.image}"
  EOF

  depends_on = [
    google_secret_manager_secret_iam_member.runner_password,
    google_secret_manager_secret_version.app_password,
    google_artifact_registry_repository_iam_member.runner_reader,
    google_compute_router_nat.nat,
  ]
}

resource "google_compute_instance_group" "gpu_group" {
  count     = var.deploy_service ? 1 : 0
  name      = "${var.service_name}-ig"
  zone      = var.zone
  instances = [google_compute_instance.gpu_vm[0].id]

  named_port {
    name = "http"
    port = 80
  }
}

resource "google_compute_health_check" "http" {
  count              = var.deploy_service ? 1 : 0
  name               = "${var.service_name}-hc"
  check_interval_sec = 10
  timeout_sec        = 5

  http_health_check {
    port         = 80
    request_path = "/healthz"
  }
}

resource "google_compute_backend_service" "app" {
  count                 = var.deploy_service ? 1 : 0
  name                  = "${var.service_name}-backend"
  protocol              = "HTTP"
  port_name             = "http"
  timeout_sec           = 300
  load_balancing_scheme = "EXTERNAL_MANAGED"
  health_checks         = [google_compute_health_check.http[0].id]

  backend {
    group           = google_compute_instance_group.gpu_group[0].id
    balancing_mode  = "UTILIZATION"
    capacity_scaler = 1.0
  }
}

resource "google_compute_url_map" "app" {
  count           = var.deploy_service ? 1 : 0
  name            = "${var.service_name}-urlmap"
  default_service = google_compute_backend_service.app[0].id
}

resource "google_compute_target_http_proxy" "app" {
  count   = var.deploy_service ? 1 : 0
  name    = "${var.service_name}-proxy"
  url_map = google_compute_url_map.app[0].id
}

resource "google_compute_global_address" "app" {
  count = var.deploy_service ? 1 : 0
  name  = "${var.service_name}-ip"
}

resource "google_compute_global_forwarding_rule" "app" {
  count                 = var.deploy_service ? 1 : 0
  name                  = "${var.service_name}-http-rule"
  target                = google_compute_target_http_proxy.app[0].id
  port_range            = "80"
  load_balancing_scheme = "EXTERNAL_MANAGED"
  ip_address            = google_compute_global_address.app[0].id
}
