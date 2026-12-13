# CI/CD & GitHub OIDC Guide

## 1. Branch-to-Environment Mapping

| Git Branch | Workflow File | Target Environment | Approval Gate |
|---|---|---|---|
| Pull Requests | `terraform-validation.yml` | None (Validation only) | Checkov + Terraform Validate |
| `dev` | `deploy-dev.yml` | **DEV** | Automated tests + Checkov |
| `release` | `deploy-staging.yml` | **STAGING** | Automated tests + Checkov |
| `main` | `deploy-prod.yml` | **PROD** | GitHub Environment Reviewer or manual `DEPLOY PROD` dispatch |
| Manual Dispatch | `rollback.yml` | **DEV / STAGING / PROD** | Must type `ROLLBACK` |

## 2. How GitHub OIDC Works (No Long-Lived Secrets)

1. Bootstrap creates the AWS IAM OIDC Provider (`https://token.actions.githubusercontent.com`).
2. Each Terraform environment creates an IAM role (`clouddeployx-<env>-github-deploy-role`) whose trust policy checks:
   - `aud == "sts.amazonaws.com"`
   - `sub` matches `repo:<github_org>/<github_repo>:ref:refs/heads/<branch>` or `:environment:<env>`
3. GitHub Actions calls `aws-actions/configure-aws-credentials@v4` with `role-to-assume`, receiving temporary credentials valid for the job duration only.

## 3. Required GitHub Repository Variables (Non-Secret)

Configure these under **Settings -> Secrets and variables -> Actions -> Variables** (or via `gh variable set` in `COMMANDS.md` Step 14):

- `AWS_REGION` = `ap-south-1`
- `DEV_ROLE_ARN`, `DEV_S3_BUCKET`, `DEV_CF_DIST_ID`, `DEV_CF_DOMAIN`
- `STAGING_ROLE_ARN`, `STAGING_S3_BUCKET`, `STAGING_CF_DIST_ID`, `STAGING_CF_DOMAIN`
- `PROD_ROLE_ARN`, `PROD_S3_BUCKET`, `PROD_CF_DIST_ID`, `PROD_CF_DOMAIN`

*(Notice: No AWS Access Keys are ever added to GitHub Secrets!)*

## 4. Production Approval Alternatives

- **GitHub Pro / Team / Public Repo:** Configure **Required Reviewers** under **Settings -> Environments -> `prod`**.
- **GitHub Free Private Repo (where environment reviewers are unavailable):** Trigger `deploy-prod.yml` manually via **Actions -> Deploy PROD -> Run workflow** and enter `DEPLOY PROD` in `confirm_prod`, or protect `main` via Pull Request reviews.
