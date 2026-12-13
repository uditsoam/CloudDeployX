output "distribution_id" {
  description = "CloudFront distribution ID (empty in github_pages fallback mode)."
  value       = var.enable_cloudfront_distribution ? aws_cloudfront_distribution.this[0].id : ""
}

output "distribution_arn" {
  description = "CloudFront distribution ARN (empty in github_pages fallback mode)."
  value       = var.enable_cloudfront_distribution ? aws_cloudfront_distribution.this[0].arn : ""
}

output "domain_name" {
  description = "Default CloudFront distribution domain name (empty in github_pages fallback mode)."
  value       = var.enable_cloudfront_distribution ? aws_cloudfront_distribution.this[0].domain_name : ""
}

output "oac_id" {
  description = "CloudFront Origin Access Control ID."
  value       = aws_cloudfront_origin_access_control.this.id
}
