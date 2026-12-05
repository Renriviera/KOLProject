output "repository_url" {
  value       = "${var.region}-docker.pkg.dev/${var.project_id}/${google_artifact_registry_repository.kol.repository_id}"
  description = "Artifact Registry repository path"
}

output "service_url" {
  value       = var.deploy_service ? "http://${google_compute_global_address.app[0].address}" : null
  description = "Public URL of the CAR-T KOL Navigator"
}

output "stop_command" {
  value       = var.deploy_service ? "gcloud compute instances stop ${google_compute_instance.gpu_vm[0].name} --zone=${var.zone} --project=${var.project_id}" : null
  description = "Stop the GPU VM when idle to save credits"
}

output "start_command" {
  value       = var.deploy_service ? "gcloud compute instances start ${google_compute_instance.gpu_vm[0].name} --zone=${var.zone} --project=${var.project_id}" : null
  description = "Start the GPU VM again"
}
