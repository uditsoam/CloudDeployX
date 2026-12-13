# CloudDeployX Security Architecture & Checkov Compliance

## 1. Defense-in-Depth Controls

| Layer | Security Control | Implementation |
|---|---|---|
| **Storage (S3)** | Block Public Access | All 4 `aws_s3_bucket_public_access_block` flags `true` |
| **Storage (S3)** | Bucket Ownership | `BucketOwnerEnforced` (ACLs disabled) |
| **Storage (S3)** | Encryption at Rest | SSE-S3 (`AES256`) with bucket keys on website & state buckets |
| **Storage (S3)** | TLS Enforcement | Bucket policy explicitly denies `aws:SecureTransport = false` |
| **CDN (CloudFront)** | Origin Access Control | SigV4 OAC; S3 policy allows `cloudfront.amazonaws.com` on `/live/*` only |
| **CDN (CloudFront)** | HTTPS Enforcement | `viewer_protocol_policy = "redirect-to-https"` |
| **Browser Headers** | Security Headers Policy | HSTS, `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, CSP, Referrer-Policy |
| **CI/CD Auth** | Keyless OIDC Federation | GitHub OIDC short-lived STS tokens; zero AWS keys in GitHub Secrets |
| **CI/CD IAM** | Branch/Env Scoping | Trust policy restricts `sub` to exact repo, branch, and environment |
| **IaC Scanning** | Checkov Gate | Blocks Terraform deploys when critical checks fail |

## 2. Verifying Private S3 Isolation

After deployment, `automation/health_check.py` directly requests:
`https://<bucket-name>.s3.ap-south-1.amazonaws.com/live/index.html`

The check **passes only if S3 returns `403 Forbidden`**, proving direct bucket bypass is impossible.

## 3. Documented Checkov Exceptions (`.checkov.yml`)

CloudDeployX never silently ignores security checks. Every skipped check in `.checkov.yml` is an intentional, cost-saving educational tradeoff:

1. **`CKV_AWS_145` / `CKV_AWS_158` (KMS CMK for S3 & CloudWatch Logs):** SSE-S3 (`AES256`) and CloudWatch AWS-managed AES-256 encryption are enabled at zero extra cost; customer-managed KMS keys cost \$1/month per key.
2. **`CKV_AWS_144` (S3 Cross-Region Replication):** Single-region `ap-south-1` lab avoids doubling storage/replication charges.
3. **`CKV_AWS_68` / `CKV2_AWS_47` (AWS WAFv2 on CloudFront):** WAFv2 adds ~\$5+/month per ACL. Recommended for real commercial production workloads.
4. **`CKV_AWS_18` / `CKV_AWS_86` (S3 & CloudFront Raw Access Logging):** CloudWatch metrics and deployment audit logs are enabled without creating extra log buckets.
5. **`CKV2_AWS_42` / `CKV_AWS_174` (Custom SSL Cert & TLSv1.2_2021):** Uses free `*.cloudfront.net` HTTPS by default; providing `custom_domain` + `acm_certificate_arn` (`us-east-1`) automatically upgrades to `TLSv1.2_2021`.
6. **`CKV_AWS_310` / `CKV2_AWS_62` / `CKV_AWS_374`:** Single-origin S3 + release rollback, Python-driven health checks, and global public demo access.
