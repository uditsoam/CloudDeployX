output "aws_account_id" {
  description = "AWS Account ID hosting the CloudDeployX remote state."
  value       = data.aws_caller_identity.current.account_id
}

output "state_bucket_name" {
  description = "S3 bucket name for Terraform remote state and native lockfiles."
  value       = aws_s3_bucket.tfstate.id
}

output "state_bucket_arn" {
  description = "ARN of the Terraform remote state S3 bucket."
  value       = aws_s3_bucket.tfstate.arn
}

output "state_bucket_region" {
  description = "AWS region of the Terraform remote state bucket."
  value       = var.aws_region
}

output "github_oidc_provider_arn" {
  description = "ARN of the GitHub Actions OIDC provider (empty if disabled)."
  value       = var.create_github_oidc_provider ? aws_iam_openid_connect_provider.github[0].arn : ""
}
