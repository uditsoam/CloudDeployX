variable "project_name" {
  description = "Project prefix for IAM role naming."
  type        = string
}

variable "environment" {
  description = "Environment name (dev, staging, prod)."
  type        = string
}

variable "enable_github_oidc" {
  description = "Set true to create the GitHub OIDC deployment IAM role."
  type        = bool
  default     = true
}

variable "github_org" {
  description = "GitHub username or organization owning the repository."
  type        = string
  default     = "your-github-username"
}

variable "github_repo" {
  description = "GitHub repository name."
  type        = string
  default     = "CloudDeployX"
}

variable "oidc_provider_arn" {
  description = "Optional existing GitHub OIDC provider ARN. Leave empty to derive from current account ID."
  type        = string
  default     = ""
}

variable "website_bucket_arn" {
  description = "ARN of the target environment S3 website bucket."
  type        = string
}

variable "enable_cloudfront" {
  description = "Grant CloudFront invalidation permissions when hosting_mode is cloudfront."
  type        = bool
  default     = false
}

variable "cloudfront_distribution_arn" {
  description = "ARN of the target environment CloudFront distribution (optional in github_pages mode)."
  type        = string
  default     = ""
}
