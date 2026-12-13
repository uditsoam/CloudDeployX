variable "project_name" {
  description = "Project prefix for monitoring resources."
  type        = string
}

variable "environment" {
  description = "Environment name (dev, staging, prod)."
  type        = string
}

variable "enable_cloudfront_monitoring" {
  description = "Create CloudFront CloudWatch alarm and dashboard when hosting_mode is cloudfront."
  type        = bool
  default     = false
}

variable "cloudfront_distribution_id" {
  description = "CloudFront distribution ID to monitor (optional in github_pages mode)."
  type        = string
  default     = ""
}

variable "log_retention_days" {
  description = "CloudWatch Logs retention period in days."
  type        = number
  default     = 14
}

variable "alert_email" {
  description = "Optional email address for CloudWatch alarm SNS notifications."
  type        = string
  default     = ""
}
