output "response_headers_policy_id" {
  description = "ID of the CloudFront security response headers policy."
  value       = aws_cloudfront_response_headers_policy.security_headers.id
}
