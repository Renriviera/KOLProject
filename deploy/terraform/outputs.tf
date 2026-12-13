output "service_url" {
  description = "Public HTTPS URL of the Cloud Run service"
  value       = google_cloud_run_v2_service.app.uri
}

output "image_url" {
  description = "Artifact Registry image path"
  value       = "${var.region}-docker.pkg.dev/${var.project_id}/${google_artifact_registry_repository.kol.repository_id}/${var.service_name}:${var.image_tag}"
}
