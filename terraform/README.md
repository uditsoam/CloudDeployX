# CloudDeployX Terraform Architecture

This directory holds all Infrastructure as Code (IaC) for **CloudDeployX** using Terraform `>= 1.10.0` and AWS Provider `~> 5.80`.

## Directory Layout

- `bootstrap/` — Creates the shared remote state S3 bucket (`clouddeployx-tfstate-<account_id>-ap-south-1`) with versioning, AES256 encryption, Public Access Block, TLS-only bucket policy, and the account-wide GitHub OIDC provider.
- `modules/s3/` — Private S3 website bucket (Block Public Access, SSE-S3 AES256, versioning, lifecycle cleanup).
- `modules/security/` — CloudFront HTTP security response headers policy (HSTS, CSP, X-Frame-Options, X-Content-Type-Options) and optional AWS Budget alert.
- `modules/cloudfront/` — CloudFront distribution with Origin Access Control (OAC), `origin_path = "/live"`, HTTPS redirect, custom 403/404 handling, and S3 bucket policy restricted to `/live/*`.
- `modules/iam/` — Least-privilege GitHub Actions OIDC deployment role scoped to each environment's S3 bucket and CloudFront distribution.
- `modules/monitoring/` — CloudWatch Logs group (`ap-south-1`), CloudFront 5xx alarm (`us-east-1`), SNS topic (optional), and CloudWatch dashboard (`us-east-1`).
- `environments/{dev,staging,prod}/` — Independent environment stacks with separate S3 remote state keys and `use_lockfile = true` native S3 state locking.

## State Locking

Terraform 1.10+ supports native S3 lockfiles (`use_lockfile = true`), removing the need for an extra DynamoDB lock table while keeping costs minimal.
