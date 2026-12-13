variable "enable_cloudfront_distribution" {
  description = "When false (e.g. github_pages fallback mode), skips CloudFront distribution creation while keeping OAC/cache policy intact."
  type        = bool
  default     = false
}

variable "project_name" {
  description = "Project prefix for CloudFront resources."
  type        = string
}

variable "environment" {
  description = "Environment name (dev, staging, prod)."
  type        = string
}

variable "bucket_id" {
  description = "S3 bucket ID to attach the OAC bucket policy."
  type        = string
}

variable "bucket_arn" {
  description = "S3 bucket ARN."
  type        = string
}

variable "bucket_regional_domain_name" {
  description = "Regional S3 REST domain name for the CloudFront origin."
  type        = string
}

variable "response_headers_policy_id" {
  description = "CloudFront response headers policy ID."
  type        = string
}

variable "price_class" {
  description = "CloudFront edge price class (PriceClass_100, PriceClass_200, or PriceClass_All)."
  type        = string
  default     = "PriceClass_200"
}

variable "default_ttl" {
  description = "Default cache TTL in seconds."
  type        = number
  default     = 300
}

variable "max_ttl" {
  description = "Maximum cache TTL in seconds."
  type        = number
  default     = 86400
}

variable "custom_domain" {
  description = "Optional custom CNAME alias for CloudFront."
  type        = string
  default     = ""
}

variable "acm_certificate_arn" {
  description = "Optional ACM certificate ARN in us-east-1 for custom domain HTTPS."
  type        = string
  default     = ""
}
