# CloudDeployX System Architecture

## 1. High-Level Multi-Environment Architecture

CloudDeployX isolates **DEV**, **STAGING**, and **PROD** into completely separate AWS resource stacks while reusing identical hardened Terraform modules.

> **Emergency Fallback Mode (`hosting_mode = "github_pages"`):** When AWS CloudFront distribution creation is blocked pending account verification (HTTP 403), `hosting_mode = "github_pages"` serves `/dev/`, `/staging/`, and `/prod/` via GitHub Pages while preserving private AWS S3 release storage, versioning, OIDC IAM roles, and the CloudFront OAC Terraform codebase (`hosting_mode = "cloudfront"`).

```mermaid
flowchart LR
  Dev["Developer / GitHub Actions"] -->|"OIDC STS Token (No Static Keys)"| IAM["Environment IAM Role"]
  Dev -->|"terraform apply (ap-south-1)"| TFState["Shared S3 State Bucket + use_lockfile"]

  subgraph ENV["Isolated Environment Stack (DEV / STAGING / PROD)"]
    IAM -->|"Sync /releases/ & /live/"| S3["Private S3 Bucket (Public Blocked, SSE-S3)"]
    IAM -->|"CreateInvalidation /*"| CF["CloudFront CDN (HTTPS Only + Security Headers)"]
    CF -->|"Origin Access Control (SigV4) -> /live/*"| S3
    CF -->|"5xxErrorRate Metrics (us-east-1)"| CW["CloudWatch Alarm & Dashboard"]
  end

  User["End User Browser"] -->|"HTTPS Request"| CF
```

## 2. Release Isolation Inside S3

Each environment S3 bucket uses three logical prefixes:

| S3 Prefix | Public / CloudFront Access | Purpose |
|---|---|---|
| `live/` | CloudFront OAC `s3:GetObject` ONLY (`origin_path = "/live"`) | Active served website files |
| `releases/<release_id>/` | **Private** (denied to CloudFront & public) | Immutable archived release snapshots |
| `metadata/` | **Private** (denied to CloudFront & public) | `current-release.json`, `release-history.json`, `.deploy.lock` |

## 3. Terraform Remote State Architecture

- **Bootstrap Layer** (`terraform/bootstrap/`): Creates `clouddeployx-tfstate-<account_id>-ap-south-1` with versioning, AES256 encryption, Public Access Block, TLS-only policy, and the account-wide GitHub OIDC provider.
- **Native State Locking**: Terraform `>= 1.10` (`use_lockfile = true`) writes a `.tflock` file directly inside S3 during `plan`/`apply`, eliminating DynamoDB costs.
- **State Keys**:
  - `environments/dev/terraform.tfstate`
  - `environments/staging/terraform.tfstate`
  - `environments/prod/terraform.tfstate`

## 4. Multi-Account Readiness

Because each environment directory (`dev`, `staging`, `prod`) has its own `versions.tf`, `backend.tf`, and `terraform.tfvars`, migrating `prod` to a dedicated AWS account later only requires changing `aws_profile` and bootstrapping a state bucket in the target account.
