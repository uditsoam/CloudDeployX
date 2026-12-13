# CloudDeployX — College Project Report

**Project Title:** CloudDeployX – Intelligent Multi-Environment Deployment & Rollback Platform  
**Primary Region:** `ap-south-1` (Mumbai) | **Edge Network:** Amazon CloudFront  
**Infrastructure as Code:** Terraform (`>= 1.10.0`) | **CI/CD:** GitHub Actions (OIDC)

---

## 1. Problem Statement

Modern web applications deployed manually through cloud consoles suffer from critical operational and security weaknesses:
1. **Configuration Drift & Human Error:** Manually clicking through S3 and CloudFront settings across DEV, STAGING, and PROD causes inconsistent headers, broken caching, or accidentally exposed S3 buckets.
2. **Insecure CI/CD Credentials:** Storing long-lived AWS IAM Access Keys inside GitHub Secrets creates a permanent credential theft risk.
3. **Lack of Atomic Rollback:** Overwriting files directly in S3 leaves broken releases live when a CSS/JS bundle fails to upload or metadata breaks; S3 file-level versioning alone does not provide atomic application rollback.

---

## 2. Proposed Solution

**CloudDeployX** introduces an automated, security-gated deployment platform that provisions three isolated AWS environments (`dev`, `staging`, `prod`) using modular Terraform, validates configurations with Checkov before deployment, authenticates GitHub Actions via keyless OIDC federation, archives immutable release snapshots before publishing, and automatically rolls back any release that fails post-deployment HTTPS and asset health checks.

---

## 3. Project Objectives

- Automate provisioning of isolated **DEV**, **STAGING**, and **PROD** cloud infrastructure using reusable Terraform modules.
- Enforce zero-trust static origin security via **S3 Block Public Access**, **SSE-S3 encryption**, **TLS-only bucket policies**, and **CloudFront Origin Access Control (OAC)**.
- Eliminate static CI/CD credentials using **GitHub Actions OIDC** and least-privilege IAM roles.
- Implement **security-gated CI/CD** with `terraform fmt`, `terraform validate`, and **Checkov**.
- Build an **atomic release & self-healing rollback engine** with release history tracking, deployment locking, and automated health probes.

---

## 4. Technology Stack

| Layer | Technologies |
|---|---|
| **Cloud Platform** | AWS S3, Amazon CloudFront, AWS IAM (OIDC), AWS CloudWatch, AWS Budgets (optional) |
| **Infrastructure as Code** | Terraform `>= 1.10.0` (with native `use_lockfile` S3 locking), AWS Provider `~> 5.80` |
| **Security & Compliance** | Checkov, S3 Block Public Access, CloudFront OAC, HSTS/CSP Security Headers |
| **Automation & Scripting** | Python 3.12 (standard library), Windows PowerShell 5.1, AWS CLI v2 |
| **CI/CD** | GitHub Actions (`terraform-validation`, `deploy-dev`, `deploy-staging`, `deploy-prod`, `rollback`) |
| **Frontend Application** | Responsive Dark-Theme HTML5, CSS3, Vanilla JavaScript (zero backend/database) |

---

## 5. System Architecture

```mermaid
flowchart TB
  subgraph CI["Source & Automation"]
    GH["GitHub Actions (dev / release / main)"]
    PS["PowerShell 5.1 + Python Engine"]
  end

  subgraph SEC["Security & State"]
    OIDC["GitHub OIDC Provider + Scoped IAM Roles"]
    TFSTATE["Bootstrap S3 State Bucket (use_lockfile)"]
  end

  subgraph AWS["Environment Stack (Replicated for DEV, STAGING, PROD)"]
    S3["Private S3 Bucket (/live, /releases, /metadata)"]
    CF["CloudFront CDN (HTTPS Redirect + OAC + Security Headers)"]
    CW["CloudWatch 5xx Alarm & Dashboard (us-east-1)"]
  end

  GH -->|"Short-Lived STS Token"| OIDC
  PS -->|"profile: clouddeployx"| TFSTATE
  OIDC --> S3
  OIDC --> CF
  CF -->|"SigV4 OAC -> /live/* only"| S3
  CF --> CW
```

### 5.1 Terraform Architecture
- `terraform/bootstrap/`: Creates the encrypted, versioned state bucket and account-wide GitHub OIDC provider.
- `terraform/modules/{s3,security,cloudfront,iam,monitoring}/`: Reusable modules shared across environments.
- `terraform/environments/{dev,staging,prod}/`: Independent root stacks storing state under `environments/<env>/terraform.tfstate`.

### 5.2 Security Architecture
- S3 buckets enforce `BucketOwnerEnforced`, `BlockPublicAccess`, `AES256`, and deny non-HTTPS requests.
- CloudFront reads only `/live/*` via SigV4 OAC; `/releases/*` and `/metadata/*` remain completely unreachable from the internet.
- IAM deployment roles prohibit `*` resource access and omit IAM/EC2/state-deletion privileges.

---

## 6. Deployment & Rollback Lifecycles

```mermaid
sequenceDiagram
  participant Op as Operator / GitHub Actions
  participant Eng as Python Deploy Engine
  participant S3 as Private S3 Bucket
  participant CF as CloudFront CDN

  Op->>Eng: Trigger deploy (env, version)
  Eng->>S3: Acquire metadata/.deploy.lock
  Eng->>S3: Archive snapshot to releases/<release_id>/
  Eng->>S3: Sync bundle to live/ (--delete)
  Eng->>CF: Create invalidation /* & wait
  Eng->>CF: Run Health Checks (HTTPS, redirect, assets, S3 403)
  alt Health Checks Pass
    Eng->>S3: Update metadata/current-release.json & history (STABLE)
  else Health Checks Fail
    Eng->>S3: Sync previous stable /releases/<prev_id>/ -> /live/
    Eng->>CF: Invalidate /* & re-verify recovery
    Eng->>S3: Record FAILED + ROLLED_BACK_STABLE
  end
  Eng->>S3: Release metadata/.deploy.lock
```

---

## 7. Project Uniqueness, Advantages & Limitations

### Uniqueness & Advantages
- **True Atomic Rollback:** Separates immutable `/releases/` snapshots from `/live/` serving paths rather than relying on fragile per-file S3 object versions.
- **Zero-Key CI/CD:** Uses GitHub OIDC federation with branch/environment trust restrictions.
- **Cost-Minimal IaC:** Uses Terraform 1.10+ native S3 lockfiles (`use_lockfile`), eliminating DynamoDB costs, NAT Gateways, and idle compute servers.
- **Live Environment Telemetry:** Each site displays active environment banners (`DEV`, `STAGING`, `PROD`) and release metadata for instant visual verification.

### Current Limitations
- Uses default `*.cloudfront.net` domain unless optional Route 53 + ACM (`us-east-1`) variables are configured.
- AWS WAFv2 and S3 Cross-Region Replication are intentionally excluded to prevent fixed monthly educational billing charges.

### Future Scope
- Multi-account AWS Organizations isolation (separate AWS accounts for DEV, STAGING, PROD).
- Optional AWS WAFv2 managed rule groups and custom domain automation with Route 53 + ACM.
- Canary weighted CloudFront routing via CloudFront Functions or Lambda@Edge.

---

## 8. College Viva Questions & Answers

1. **Q: Why use CloudFront Origin Access Control (OAC) instead of making the S3 bucket public?**  
   **A:** Making S3 public exposes the origin directly, bypassing CloudFront HTTPS enforcement, security headers, and edge caching. OAC keeps S3 100% private (`BlockPublicAccess = true`) and authenticates only CloudFront requests using AWS SigV4.

2. **Q: How does Terraform lock state without a DynamoDB table?**  
   **A:** Terraform `>= 1.10` supports `use_lockfile = true` in the S3 backend, which creates a `.tflock` lock object inside the S3 state bucket using conditional writes.

3. **Q: Why is GitHub OIDC safer than storing AWS Access Keys in GitHub Secrets?**  
   **A:** Static IAM keys never expire until rotated and can be leaked. OIDC issues short-lived STS tokens scoped to a single repository, branch, and environment for the duration of one workflow job.

4. **Q: Why aren't CloudWatch alarms for CloudFront created in `ap-south-1`?**  
   **A:** Amazon CloudFront is a global edge service whose CloudWatch metrics (`AWS/CloudFront`) are published exclusively in `us-east-1`, so our monitoring module uses an `aws.us_east_1` provider alias for the alarm and dashboard.

5. **Q: Why isn't S3 Object Versioning sufficient for rollback?**  
   **A:** S3 versioning tracks individual objects, not atomic multi-file website releases, and doesn't remove newly introduced broken files or update release metadata. CloudDeployX stores full snapshots under `/releases/<id>/` and restores `/live/` atomically with `--delete`.
