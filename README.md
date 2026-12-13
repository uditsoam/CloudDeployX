# CloudDeployX — Intelligent Multi-Environment Deployment & Rollback Platform

**CloudDeployX** is an end-to-end, security-gated AWS static cloud deployment and automated rollback platform built with **Terraform**, **AWS CLI v2**, **Python 3.12**, **Windows PowerShell 5.1**, **Checkov**, and **GitHub Actions OIDC**.

> **Temporary Hosting Mode Notice (`github_pages` Fallback Active):**  
> Because AWS CloudFront distribution creation on this AWS account is currently blocked by **HTTP 403 account verification**, CloudDeployX defaults to `hosting_mode = "github_pages"` as a temporary public CDN substitute.  
> - **DEV, STAGING, and PROD** are served as isolated paths (`/dev/`, `/staging/`, `/prod/`) on one GitHub Pages site (`https://<github_org>.github.io/CloudDeployX/`).  
> - **AWS S3 remains 100% private** (Block Public Access, versioning, SSE-S3 encryption, TLS-only bucket policy) and stores all immutable release snapshots (`/releases/`), active mirror (`/live/`), release history ledger, and deployment locks.  
> - **Original CloudFront + OAC architecture is fully preserved** in Terraform and can be activated anytime by setting `hosting_mode = "cloudfront"` once AWS Support completes account verification.  
> - **Urgent Demo Execution Guide:** Follow [EMERGENCY_RUN.md](./EMERGENCY_RUN.md).

## Architecture Overview

```mermaid
flowchart TB
  GH["GitHub Actions (dev / release / main)"] -->|"OIDC Short-Lived STS Token"| IAM["Least-Privilege S3 IAM Role"]
  PS["Local PowerShell 5.1 CLI + Python Engine"] -->|"AWS Profile: clouddeployx"| AWS["AWS Account (ap-south-1)"]

  subgraph AWS["Multi-Environment AWS Storage & State"]
    State["Shared S3 Remote State + use_lockfile"]
    DEV_S3["DEV Private S3 (/releases, /live, /metadata)"]
    STG_S3["STAGING Private S3 (/releases, /live, /metadata)"]
    PRD_S3["PROD Private S3 (/releases, /live, /metadata)"]
  end

  subgraph PAGES["Active Public Delivery (Temporary Fallback while CloudFront Pending)"]
    GHP["GitHub Pages (gh-pages branch): /dev/ | /staging/ | /prod/"]
  end

  IAM --> DEV_S3
  IAM --> STG_S3
  IAM --> PRD_S3
  GH -->|"Publish & Rollback Sync"| GHP
  GHP -->|"HTTPS Live Site"| Browser["End Users"]
```

## Key Capabilities

- **Three Isolated Environments:** Independent `dev`, `staging`, and `prod` private S3 buckets, OIDC IAM roles, CloudWatch log groups, and Terraform remote state keys.
- **Zero-Trust Private S3:** S3 Block Public Access, `BucketOwnerEnforced`, `AES256`, and TLS-only bucket policies ensure direct S3 access returns `403 AccessDenied`.
- **Keyless GitHub OIDC CI/CD:** Short-lived AWS STS tokens restricted by repository, branch, and environment—zero AWS access keys stored in GitHub Secrets.
- **Atomic Release History & Self-Healing Rollback:** Immutable snapshots archived under private S3 `releases/<release_id>/`; automated health checks trigger instant restoration to S3 AND republish the restored release to GitHub Pages on any verification failure.
- **Preserved CloudFront OAC Path:** Flipping `hosting_mode = "cloudfront"` in `terraform.tfvars` enables CloudFront distributions, OAC bucket policies, and CloudWatch 5xx alarms without rewriting modules.

## Quick Links

- **Urgent Demo Execution Guide (CloudFront Fallback):** [EMERGENCY_RUN.md](./EMERGENCY_RUN.md)
- **Quick Start (Beginner):** [START_HERE.md](./START_HERE.md)
- **Full 20-Step Runbook:** [COMMANDS.md](./COMMANDS.md)
- **College Project Documentation & Viva Q&A:** [PROJECT_REPORT.md](./PROJECT_REPORT.md)
- **Architecture Details:** [docs/ARCHITECTURE.md](./docs/ARCHITECTURE.md)
- **AWS CLI Auth Guide:** [docs/AWS_CLI_SETUP.md](./docs/AWS_CLI_SETUP.md)
- **Security & Checkov Policy:** [docs/SECURITY.md](./docs/SECURITY.md)
- **Rollback Mechanics:** [docs/ROLLBACK_GUIDE.md](./docs/ROLLBACK_GUIDE.md)
- **Live Demo Script:** [docs/DEMO_GUIDE.md](./docs/DEMO_GUIDE.md)
