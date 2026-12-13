resource "aws_cloudfront_origin_access_control" "this" {
  name                              = "${var.project_name}-${var.environment}-oac"
  description                       = "Origin Access Control for ${var.project_name} ${var.environment} S3 origin"
  origin_access_control_origin_type = "s3"
  signing_behavior                  = "always"
  signing_protocol                  = "sigv4"
}

resource "aws_cloudfront_cache_policy" "static_site" {
  name        = "${var.project_name}-${var.environment}-cache-policy"
  comment     = "Static site cache policy for ${var.project_name} (${var.environment})"
  default_ttl = var.default_ttl
  max_ttl     = var.max_ttl
  min_ttl     = 0

  parameters_in_cache_key_and_forwarded_to_origin {
    enable_accept_encoding_brotli = true
    enable_accept_encoding_gzip   = true

    cookies_config {
      cookie_behavior = "none"
    }

    headers_config {
      header_behavior = "none"
    }

    query_strings_config {
      query_string_behavior = "none"
    }
  }
}

resource "aws_cloudfront_distribution" "this" {
  #checkov:skip=CKV2_AWS_32:Policy dependency verified through Terraform plan module references. Verify attachment after apply.
  count               = var.enable_cloudfront_distribution ? 1 : 0
  enabled             = true
  is_ipv6_enabled     = true
  comment             = "CloudDeployX ${upper(var.environment)} Distribution"
  default_root_object = "index.html"
  price_class         = var.price_class
  aliases             = var.custom_domain != "" ? [var.custom_domain] : []

  origin {
    domain_name              = var.bucket_regional_domain_name
    origin_id                = "s3-oac-${var.environment}"
    origin_path              = "/live"
    origin_access_control_id = aws_cloudfront_origin_access_control.this.id
  }

  default_cache_behavior {
    target_origin_id           = "s3-oac-${var.environment}"
    viewer_protocol_policy     = "redirect-to-https"
    allowed_methods            = ["GET", "HEAD"]
    cached_methods             = ["GET", "HEAD"]
    compress                   = true
    cache_policy_id            = aws_cloudfront_cache_policy.static_site.id
    response_headers_policy_id = var.response_headers_policy_id
  }

  custom_error_response {
    error_code            = 403
    response_code         = 404
    response_page_path    = "/error.html"
    error_caching_min_ttl = 10
  }

  custom_error_response {
    error_code            = 404
    response_code         = 404
    response_page_path    = "/error.html"
    error_caching_min_ttl = 10
  }

  restrictions {
    geo_restriction {
      restriction_type = "none"
    }
  }

  viewer_certificate {
    cloudfront_default_certificate = var.acm_certificate_arn == ""
    acm_certificate_arn            = var.acm_certificate_arn != "" ? var.acm_certificate_arn : null
    ssl_support_method             = var.acm_certificate_arn != "" ? "sni-only" : null
    minimum_protocol_version       = var.acm_certificate_arn != "" ? "TLSv1.2_2021" : "TLSv1"
  }

  tags = {
    Name        = "${var.project_name}-${var.environment}-cdn"
    Environment = var.environment
  }
}

data "aws_iam_policy_document" "s3_oac_policy" {
  count = var.enable_cloudfront_distribution ? 1 : 0

  statement {
    sid     = "DenyInsecureTransport"
    effect  = "Deny"
    actions = ["s3:*"]

    principals {
      type        = "*"
      identifiers = ["*"]
    }

    resources = [
      var.bucket_arn,
      "${var.bucket_arn}/*"
    ]

    condition {
      test     = "Bool"
      variable = "aws:SecureTransport"
      values   = ["false"]
    }
  }

  statement {
    sid     = "AllowCloudFrontOACReadLivePrefixOnly"
    effect  = "Allow"
    actions = ["s3:GetObject"]

    principals {
      type        = "Service"
      identifiers = ["cloudfront.amazonaws.com"]
    }

    resources = ["${var.bucket_arn}/live/*"]

    condition {
      test     = "StringEquals"
      variable = "AWS:SourceArn"
      values   = [aws_cloudfront_distribution.this[0].arn]
    }
  }
}

resource "aws_s3_bucket_policy" "website_oac" {
  count  = var.enable_cloudfront_distribution ? 1 : 0
  bucket = var.bucket_id
  policy = data.aws_iam_policy_document.s3_oac_policy[0].json
}

data "aws_iam_policy_document" "s3_tls_only" {
  count = var.enable_cloudfront_distribution ? 0 : 1

  statement {
    sid     = "DenyInsecureTransport"
    effect  = "Deny"
    actions = ["s3:*"]

    principals {
      type        = "*"
      identifiers = ["*"]
    }

    resources = [
      var.bucket_arn,
      "${var.bucket_arn}/*"
    ]

    condition {
      test     = "Bool"
      variable = "aws:SecureTransport"
      values   = ["false"]
    }
  }
}

resource "aws_s3_bucket_policy" "website_tls_only" {
  count  = var.enable_cloudfront_distribution ? 0 : 1
  bucket = var.bucket_id
  policy = data.aws_iam_policy_document.s3_tls_only[0].json
}

