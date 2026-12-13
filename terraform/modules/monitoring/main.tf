terraform {
  required_providers {
    aws = {
      source                = "hashicorp/aws"
      configuration_aliases = [aws.us_east_1]
    }
  }
}

# Deployment & Rollback Audit Log Group (primary region)
resource "aws_cloudwatch_log_group" "deployments" {
  name              = "/clouddeployx/${var.environment}/deployments"
  retention_in_days = var.log_retention_days

  tags = {
    Name        = "${var.project_name}-${var.environment}-deployment-logs"
    Environment = var.environment
  }
}

# Optional SNS Alert Topic in us-east-1 (CloudFront CloudWatch alarms reside in us-east-1)
resource "aws_sns_topic" "alerts" {
  count             = var.alert_email != "" ? 1 : 0
  provider          = aws.us_east_1
  name              = "${var.project_name}-${var.environment}-alerts"
  kms_master_key_id = "alias/aws/sns"

  tags = {
    Name        = "${var.project_name}-${var.environment}-alerts"
    Environment = var.environment
  }
}

resource "aws_sns_topic_subscription" "email" {
  count     = var.alert_email != "" ? 1 : 0
  provider  = aws.us_east_1
  topic_arn = aws_sns_topic.alerts[0].arn
  protocol  = "email"
  endpoint  = var.alert_email
}

# CloudFront 5xx Error Rate Alarm (CloudFront metrics are published in us-east-1)
resource "aws_cloudwatch_metric_alarm" "cloudfront_5xx" {
  count               = var.enable_cloudfront_monitoring && var.cloudfront_distribution_id != "" ? 1 : 0
  provider            = aws.us_east_1
  alarm_name          = "${var.project_name}-${var.environment}-cf-5xx-alarm"
  alarm_description   = "Triggers when CloudFront 5xx error rate exceeds 5% in ${var.environment}"
  comparison_operator = "GreaterThanThreshold"
  evaluation_periods  = 2
  metric_name         = "5xxErrorRate"
  namespace           = "AWS/CloudFront"
  period              = 300
  statistic           = "Average"
  threshold           = 5
  treat_missing_data  = "notBreaching"

  dimensions = {
    DistributionId = var.cloudfront_distribution_id
    Region         = "Global"
  }

  alarm_actions = var.alert_email != "" ? [aws_sns_topic.alerts[0].arn] : []
  ok_actions    = var.alert_email != "" ? [aws_sns_topic.alerts[0].arn] : []

  tags = {
    Name        = "${var.project_name}-${var.environment}-cf-5xx-alarm"
    Environment = var.environment
  }
}

# CloudWatch Dashboard for CloudFront Traffic & Error Telemetry
resource "aws_cloudwatch_dashboard" "this" {
  count          = var.enable_cloudfront_monitoring && var.cloudfront_distribution_id != "" ? 1 : 0
  provider       = aws.us_east_1
  dashboard_name = "${var.project_name}-${var.environment}-dashboard"

  dashboard_body = jsonencode({
    widgets = [
      {
        type   = "metric"
        x      = 0
        y      = 0
        width  = 12
        height = 6
        properties = {
          title   = "CloudFront Requests (${upper(var.environment)})"
          region  = "us-east-1"
          stat    = "Sum"
          period  = 300
          metrics = [["AWS/CloudFront", "Requests", "DistributionId", var.cloudfront_distribution_id, "Region", "Global"]]
        }
      },
      {
        type   = "metric"
        x      = 12
        y      = 0
        width  = 12
        height = 6
        properties = {
          title  = "CloudFront 4xx / 5xx Error Rate (${upper(var.environment)})"
          region = "us-east-1"
          stat   = "Average"
          period = 300
          metrics = [
            ["AWS/CloudFront", "4xxErrorRate", "DistributionId", var.cloudfront_distribution_id, "Region", "Global"],
            ["AWS/CloudFront", "5xxErrorRate", "DistributionId", var.cloudfront_distribution_id, "Region", "Global"]
          ]
        }
      }
    ]
  })
}
