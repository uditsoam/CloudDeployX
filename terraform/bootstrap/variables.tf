variable "project_name" {
  description = "Lowercase project identifier used for naming resources."
  type        = string
  default     = "clouddeployx"

  validation {
    condition     = can(regex("^[a-z0-9-]+$", var.project_name))
    error_message = "project_name must contain only lowercase letters, numbers, and hyphens."
  }
}

variable "aws_region" {
  description = "Primary AWS region for Terraform state and S3 resources."
  type        = string
  default     = "ap-south-1"
}

variable "aws_profile" {
  description = "AWS CLI profile name for local execution. Leave empty when using OIDC or environment credentials."
  type        = string
  default     = "clouddeployx"
}

variable "create_github_oidc_provider" {
  description = "Set true to create the account-wide GitHub Actions IAM OIDC provider during bootstrap."
  type        = bool
  default     = true
}

variable "prevent_state_destroy" {
  description = "Keep true in production labs to protect Terraform state from accidental destruction."
  type        = bool
  default     = false
}
