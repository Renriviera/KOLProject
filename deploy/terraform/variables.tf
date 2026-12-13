variable "project_id" {
  type        = string
  description = "GCP project ID"
  default     = "lab4-516200"
}

variable "region" {
  type        = string
  description = "GCP region for Artifact Registry and Cloud Run"
  default     = "us-east4"
}

variable "service_name" {
  type        = string
  description = "Cloud Run service name"
  default     = "kol-navigator"
}

variable "repository_id" {
  type        = string
  description = "Artifact Registry repository ID"
  default     = "kolproject"
}

variable "image_tag" {
  type        = string
  description = "Docker image tag"
  default     = "latest"
}

variable "openai_model" {
  type        = string
  description = "OpenAI model name"
  default     = "gpt-6.1-sol"
}

variable "openai_secret_id" {
  type        = string
  description = "Secret Manager secret ID holding OPENAI_API_KEY"
  default     = "openai-api-key"
}
