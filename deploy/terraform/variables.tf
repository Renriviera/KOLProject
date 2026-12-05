variable "project_id" {
  type        = string
  description = "Google Cloud project ID"
}

variable "region" {
  type        = string
  description = "GCP region"
  default     = "us-east4"
}

variable "zone" {
  type        = string
  description = "Compute Engine zone with g2-standard-4 (NVIDIA L4) availability"
  default     = "us-east4-a"
}

variable "repository_id" {
  type        = string
  description = "Artifact Registry Docker repository ID"
  default     = "kolproject"
}

variable "service_name" {
  type        = string
  description = "Cloud Run service name"
  default     = "kol-navigator"
}

variable "image" {
  type        = string
  description = "Full container image URI in Artifact Registry"
  default     = ""
}

variable "app_user" {
  type        = string
  description = "HTTP Basic Auth username"
  default     = "kol"
}

variable "app_password" {
  type        = string
  sensitive   = true
  description = "HTTP Basic Auth password stored in Secret Manager"
}

variable "deploy_service" {
  type        = bool
  description = "Set true after pushing the container image to deploy the GPU VM"
  default     = true
}
