output "bucket_id" {
  description = "Name (ID) of the private S3 website bucket."
  value       = aws_s3_bucket.website.id
}

output "bucket_arn" {
  description = "ARN of the private S3 website bucket."
  value       = aws_s3_bucket.website.arn
}

output "bucket_regional_domain_name" {
  description = "Regional S3 REST domain name used as the CloudFront origin."
  value       = aws_s3_bucket.website.bucket_regional_domain_name
}
