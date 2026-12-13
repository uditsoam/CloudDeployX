variable "hosting_mode" {
  description = "Public delivery mode: 'github_pages' (emergency fallback while CloudFront verification is pending) or 'cloudfront'."
  type        = string
  default     = "github_pages"

  validation {
    condition     = contains(["github_pages", "cloudfront"], var.hosting_mode)
    error_message = "hosting_mode must be 'github_pages' or 'cloudfront'."
  }
}

variable "github_pages_base_url" {
  description = "Optional GitHub Pages root URL override (defaults to https://<github_org>.github.io/<github_repo>)."
  type        = string
  default     = ""
}

variable "project_name" {
  description = "Lowercase project identifier."
  type        = string
  default     = "clouddeployx"
}

variable "environment" {
  description = "Target deployment environment."
  type        = string
  default     = "dev"
}

variable "aws_region" {
  description = "Primary AWS region."
  type        = string
  default     = "ap-south-1"
}

variable "aws_profile" {
  description = "AWS CLI profile for local runs. Set empty string in CI/CD OIDC."
  type        = string
  default     = "clouddeployx"
}

variable "force_destroy" {
  description = "Allow Terraform destroy on non-empty S3 bucket (true convenient for dev)."
  type        = bool
  default     = true
}

variable "noncurrent_version_retention_days" {
  description = "Days to keep old S3 object versions."
  type        = number
  default     = 14
}

variable "price_class" {
  description = "CloudFront edge price class."
  type        = string
  default     = "PriceClass_200"
}

variable "default_ttl" {
  description = "Default CloudFront cache TTL in seconds."
  type        = number
  default     = 60
}

variable "max_ttl" {
  description = "Max CloudFront cache TTL in seconds."
  type        = number
  default     = 3600
}

variable "custom_domain" {
  description = "Optional custom domain alias."
  type        = string
  default     = ""
}

variable "acm_certificate_arn" {
  description = "Optional ACM certificate ARN in us-east-1."
  type        = string
  default     = ""
}

variable "enable_github_oidc" {
  description = "Create the GitHub OIDC deployment IAM role for this environment."
  type        = bool
  default     = true
}

variable "github_org" {
  description = "GitHub username or organization name."
  type        = string
  default     = "your-github-username"
}

variable "github_repo" {
  description = "GitHub repository name."
  type        = string
  default     = "CloudDeployX"
}

variable "oidc_provider_arn" {
  description = "Optional GitHub OIDC provider ARN; defaults to current account provider."
  type        = string
  default     = ""
}

variable "log_retention_days" {
  description = "CloudWatch Log Group retention in days."
  type        = number
  default     = 365
}

variable "alert_email" {
  description = "Optional email for CloudWatch and Budget alerts."
  type        = string
  default     = ""
}

variable "enable_budget_alert" {
  description = "Enable optional AWS Budgets monthly threshold alert."
  type        = bool
  default     = false
}

variable "monthly_budget_limit_usd" {
  description = "Monthly budget limit in USD when enable_budget_alert is true."
  type        = number
  default     = 5
}
