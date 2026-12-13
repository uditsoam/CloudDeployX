output "log_group_name" {
  description = "CloudWatch Log Group name for deployment audit events."
  value       = aws_cloudwatch_log_group.deployments.name
}

output "alarm_name" {
  description = "CloudWatch 5xx alarm name (empty in github_pages fallback mode)."
  value       = var.enable_cloudfront_monitoring && var.cloudfront_distribution_id != "" ? aws_cloudwatch_metric_alarm.cloudfront_5xx[0].alarm_name : ""
}

output "dashboard_name" {
  description = "CloudWatch dashboard name (empty in github_pages fallback mode)."
  value       = var.enable_cloudfront_monitoring && var.cloudfront_distribution_id != "" ? aws_cloudwatch_dashboard.this[0].dashboard_name : ""
}
