# CloudDeployX College Demonstration Guide

Follow this 8-part script during your live project presentation.

## 1. Show Terraform Multi-Environment Infrastructure
- Open `terraform/modules/` and explain how `s3`, `cloudfront`, `security`, `iam`, and `monitoring` are reused across `dev`, `staging`, and `prod`.
- Run `.\scripts\status.ps1` to show the three separate S3 buckets, CloudFront distributions, and remote state isolation.

## 2. Show All Three Live Environments
- Open the **DEV**, **STAGING**, and **PROD** `website_url` links side by side in your browser.
- Point out the color-coded top environment banner (Cyan = DEV, Amber = STAGING, Emerald = PROD) and live `release-info.json` telemetry card.

## 3. Show Private S3 + OAC Security
- Copy the DEV S3 bucket name and open `https://<dev-bucket>.s3.ap-south-1.amazonaws.com/live/index.html` in the browser (or run `.\scripts\health-check.ps1 -Environment dev`).
- Show that direct S3 access returns **`403 AccessDenied`** while CloudFront serves **`200 OK`** over HTTPS.

## 4. Demonstrate Website Change & Automatic CI/CD Deployment
- Edit a headline or version on the `dev` branch, commit, and push to `dev`.
- Open GitHub Actions (`deploy-dev.yml`) to show OIDC authentication (zero AWS keys in Secrets), Checkov scanning, S3 sync, CloudFront invalidation, and health checks.

## 5. Demonstrate Security Checks (Checkov)
- Activate `.venv` and run:
  ```powershell
  checkov --config-file .checkov.yml -d terraform
  ```
- Show all critical checks passing and explain `.checkov.yml` documented cost-control exceptions.

## 6. Demonstrate Deployment Failure Detection & Automatic Rollback (DEV Only)
- Run:
  ```powershell
  .\scripts\deploy.ps1 -Environment dev -Version "1.0.9-broken" -SimulateFailure
  ```
- Show the terminal detecting the missing `/js/app.js` asset, rejecting the broken release, automatically restoring the previous stable release from `/releases/`, invalidating CloudFront, and verifying DEV recovery without touching STAGING or PROD.

## 7. Show Release History & Manual Rollback
- Run:
  ```powershell
  .\scripts\rollback.ps1 -Environment dev -List
  ```
- Point out the `STABLE`, `FAILED`, and `ROLLED_BACK_STABLE` audit trail.
