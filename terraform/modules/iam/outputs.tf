output "deploy_role_arn" {
  description = "ARN of the least-privilege GitHub OIDC deployment role (empty when disabled)."
  value       = var.enable_github_oidc ? aws_iam_role.github_deploy[0].arn : ""
}

output "deploy_role_name" {
  description = "Name of the GitHub OIDC deployment role."
  value       = var.enable_github_oidc ? aws_iam_role.github_deploy[0].name : ""
}
