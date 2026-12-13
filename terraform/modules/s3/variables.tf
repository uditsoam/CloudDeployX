variable "project_name" {
  description = "Project prefix for S3 bucket naming."
  type        = string
}

variable "environment" {
  description = "Environment name (dev, staging, prod)."
  type        = string
}

variable "force_destroy" {
  description = "Allow destroying non-empty S3 buckets (false recommended for prod)."
  type        = bool
  default     = false
}

variable "noncurrent_version_retention_days" {
  description = "Days to retain noncurrent S3 object versions before expiration."
  type        = number
  default     = 30
}
