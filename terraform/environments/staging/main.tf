locals {
  is_cloudfront  = var.hosting_mode == "cloudfront"
  pages_root_url = var.github_pages_base_url != "" ? trimsuffix(var.github_pages_base_url, "/") : "https://${lower(var.github_org)}.github.io/${var.github_repo}"
}

module "security" {
  source = "../../modules/security"

  project_name             = var.project_name
  environment              = var.environment
  enable_budget_alert      = var.enable_budget_alert
  monthly_budget_limit_usd = var.monthly_budget_limit_usd
  alert_email              = var.alert_email
}

module "s3" {
  source = "../../modules/s3"

  project_name                      = var.project_name
  environment                       = var.environment
  force_destroy                     = var.force_destroy
  noncurrent_version_retention_days = var.noncurrent_version_retention_days
}

module "cloudfront" {
  source = "../../modules/cloudfront"

  enable_cloudfront_distribution = local.is_cloudfront
  project_name                   = var.project_name
  environment                    = var.environment
  bucket_id                      = module.s3.bucket_id
  bucket_arn                     = module.s3.bucket_arn
  bucket_regional_domain_name    = module.s3.bucket_regional_domain_name
  response_headers_policy_id     = module.security.response_headers_policy_id
  price_class                    = var.price_class
  default_ttl                    = var.default_ttl
  max_ttl                        = var.max_ttl
  custom_domain                  = var.custom_domain
  acm_certificate_arn            = var.acm_certificate_arn
}

module "iam" {
  source = "../../modules/iam"

  project_name                = var.project_name
  environment                 = var.environment
  enable_github_oidc          = var.enable_github_oidc
  enable_cloudfront           = local.is_cloudfront
  github_org                  = var.github_org
  github_repo                 = var.github_repo
  oidc_provider_arn           = var.oidc_provider_arn
  website_bucket_arn          = module.s3.bucket_arn
  cloudfront_distribution_arn = module.cloudfront.distribution_arn
}

module "monitoring" {
  source = "../../modules/monitoring"

  providers = {
    aws           = aws
    aws.us_east_1 = aws.us_east_1
  }

  enable_cloudfront_monitoring = local.is_cloudfront
  project_name                 = var.project_name
  environment                  = var.environment
  cloudfront_distribution_id   = module.cloudfront.distribution_id
  log_retention_days           = var.log_retention_days
  alert_email                  = var.alert_email
}
