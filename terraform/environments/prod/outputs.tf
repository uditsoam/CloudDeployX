output "environment" {
  description = "Deployed environment name."
  value       = var.environment
}

output "hosting_mode" {
  description = "Active public hosting mode (github_pages or cloudfront)."
  value       = var.hosting_mode
}

output "s3_bucket_name" {
  description = "Private S3 bucket hosting live website assets and release snapshots."
  value       = module.s3.bucket_id
}

output "s3_bucket_arn" {
  description = "ARN of the private S3 bucket."
  value       = module.s3.bucket_arn
}

output "cloudfront_distribution_id" {
  description = "CloudFront distribution ID."
  value       = module.cloudfront.distribution_id
}

output "cloudfront_distribution_arn" {
  description = "CloudFront distribution ARN."
  value       = module.cloudfront.distribution_arn
}

output "cloudfront_domain_name" {
  description = "CloudFront distribution domain name."
  value       = module.cloudfront.domain_name
}

output "website_url" {
  description = "HTTPS URL for the deployed CloudDeployX website."
  value = local.is_cloudfront ? (
    var.custom_domain != "" ? "https://${var.custom_domain}" : "https://${module.cloudfront.domain_name}"
  ) : "${local.pages_root_url}/${var.environment}/"
}

output "deploy_role_arn" {
  description = "GitHub Actions OIDC IAM role ARN for this environment."
  value       = module.iam.deploy_role_arn
}

output "cloudwatch_log_group_name" {
  description = "CloudWatch Log Group name for deployment events."
  value       = module.monitoring.log_group_name
}

output "cloudwatch_dashboard_name" {
  description = "CloudWatch dashboard name (in us-east-1)."
  value       = module.monitoring.dashboard_name
}
