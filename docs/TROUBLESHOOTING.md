# CloudDeployX Troubleshooting Guide

## 1. `InvalidClientTokenId` or `NoCredentials` on AWS CLI
- **Cause:** The `default` profile has invalid/expired keys or `--profile clouddeployx` has not been configured.
- **Fix:** Run `aws configure --profile clouddeployx` (IAM user) or `aws sso login --profile clouddeployx` (SSO), then verify with `aws sts get-caller-identity --profile clouddeployx`.

## 2. `Error acquiring state lock` in Terraform
- **Cause:** A previous Terraform run crashed while holding the S3 `.tflock` file, or another terminal is actively applying.
- **Fix:** Confirm no other Terraform process is running, then run `terraform force-unlock <LOCK_ID>` inside the affected environment directory.

## 3. CloudFront Returns `403 AccessDenied` After First Provision
- **Cause:** CloudFront distribution was provisioned, **but no website files have been uploaded to `s3://<bucket>/live/` yet**, or `custom_error_response` is serving `/error.html` before the first deploy.
- **Fix:** Run `.\scripts\deploy.ps1 -Environment dev`. Once `live/index.html` exists, CloudFront will return `200 OK`.

## 4. Health Check Fails Immediately After Deploy
- **Cause:** Newly created CloudFront distributions can take 2-5 minutes for global DNS/edge propagation.
- **Fix:** Wait 2 minutes and re-run `.\scripts\health-check.ps1 -Environment dev -Retries 6`.

## 5. GitHub Actions OIDC Error: `Not authorized to perform sts:AssumeRoleWithWebIdentity`
- **Cause:** Either `github_org` / `github_repo` in `terraform.tfvars` does not match your exact GitHub repository (`owner/repo`), or the workflow ran from an unauthorized branch.
- **Fix:** Check `github_org` and `github_repo` in `terraform/environments/<env>/terraform.tfvars`, re-apply Terraform, and verify `dev` branch -> `dev`, `release` -> `staging`, `main` -> `prod`.

## 6. PowerShell Script Blocked by Execution Policy
- **Cause:** Windows PowerShell defaults to `Restricted` script execution policy on some machines.
- **Fix:** Run in your current PowerShell session only:
  ```powershell
  Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
  ```
