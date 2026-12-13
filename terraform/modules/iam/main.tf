data "aws_caller_identity" "current" {}

locals {
  effective_oidc_arn = var.oidc_provider_arn != "" ? var.oidc_provider_arn : "arn:aws:iam::${data.aws_caller_identity.current.account_id}:oidc-provider/token.actions.githubusercontent.com"

  branch_map = {
    dev     = "dev"
    staging = "release"
    prod    = "main"
  }

  target_branch = lookup(local.branch_map, var.environment, var.environment)

  allowed_subjects = [
    "repo:${var.github_org}@174895358/${var.github_repo}@1494924716:ref:refs/heads/${local.target_branch}",
    "repo:${var.github_org}@174895358/${var.github_repo}@1494924716:environment:${var.environment}"
  ]
}

data "aws_iam_policy_document" "github_oidc_assume" {
  count = var.enable_github_oidc ? 1 : 0

  statement {
    sid     = "AllowGitHubActionsOIDC"
    effect  = "Allow"
    actions = ["sts:AssumeRoleWithWebIdentity"]

    principals {
      type        = "Federated"
      identifiers = [local.effective_oidc_arn]
    }

    condition {
      test     = "StringEquals"
      variable = "token.actions.githubusercontent.com:aud"
      values   = ["sts.amazonaws.com"]
    }

    condition {
      test     = "StringEquals"
      variable = "token.actions.githubusercontent.com:sub"
      values   = local.allowed_subjects
    }
  }
}

resource "aws_iam_role" "github_deploy" {
  count = var.enable_github_oidc ? 1 : 0

  name                 = "${var.project_name}-${var.environment}-github-deploy-role"
  description          = "Least-privilege deployment role for GitHub Actions (${var.environment})"
  assume_role_policy   = data.aws_iam_policy_document.github_oidc_assume[0].json
  max_session_duration = 3600

  tags = {
    Name        = "${var.project_name}-${var.environment}-github-deploy-role"
    Environment = var.environment
  }
}

data "aws_iam_policy_document" "deploy_permissions" {
  count = var.enable_github_oidc ? 1 : 0

  statement {
    sid    = "S3BucketMetadataRead"
    effect = "Allow"
    actions = [
      "s3:ListBucket",
      "s3:GetBucketLocation"
    ]
    resources = [var.website_bucket_arn]
  }

  statement {
    sid    = "S3WebsiteAndReleaseObjects"
    effect = "Allow"
    actions = [
      "s3:GetObject",
      "s3:PutObject",
      "s3:DeleteObject"
    ]
    resources = ["${var.website_bucket_arn}/*"]
  }

  dynamic "statement" {
    for_each = var.enable_cloudfront && var.cloudfront_distribution_arn != "" ? [1] : []

    content {
      sid    = "CloudFrontCacheInvalidation"
      effect = "Allow"
      actions = [
        "cloudfront:CreateInvalidation",
        "cloudfront:GetInvalidation",
        "cloudfront:GetDistribution"
      ]
      resources = [var.cloudfront_distribution_arn]
    }
  }
}

resource "aws_iam_role_policy" "github_deploy" {
  count = var.enable_github_oidc ? 1 : 0

  name   = "${var.project_name}-${var.environment}-deploy-policy"
  role   = aws_iam_role.github_deploy[0].id
  policy = data.aws_iam_policy_document.deploy_permissions[0].json
}
