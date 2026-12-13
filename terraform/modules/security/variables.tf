variable "project_name" {
  description = "Project prefix for security resources."
  type        = string
}

variable "environment" {
  description = "Environment name (dev, staging, prod)."
  type        = string
}

variable "enable_budget_alert" {
  description = "Enable an optional AWS Budgets monthly cost alert."
  type        = bool
  default     = false
}

variable "monthly_budget_limit_usd" {
  description = "Monthly cost threshold in USD if enable_budget_alert is true."
  type        = number
  default     = 5
}

variable "alert_email" {
  description = "Email address for budget notifications when enabled."
  type        = string
  default     = ""
}
