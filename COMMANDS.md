# CloudDeployX — Complete Sequential Execution Runbook (`COMMANDS.md`)

Follow Steps **1 to 20** in exact order using **Windows PowerShell 5.1**.  
All outputs shown below are **illustrative examples** (not actual live AWS execution results).

---

## Step 1: Open Project Folder

- **Working directory:** Any
- **Command:**
  ```powershell
  cd "C:\Users\Udits\OneDrive\Desktop\CloudDeployX"
  ```
- **Purpose:** Moves your PowerShell session into the CloudDeployX project root.
- **Illustrative expected output:**
  ```text
  PS C:\Users\Udits\OneDrive\Desktop\CloudDeployX>
  ```
- **What to do if it fails:** Verify the folder exists on OneDrive Desktop with `Test-Path "C:\Users\Udits\OneDrive\Desktop\CloudDeployX"`. If PowerShell blocks script execution later, run `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass`.

---

## Step 2: Install Missing Tools (Checkov & Optional GitHub CLI)

Your system already has **AWS CLI v2**, **Terraform v1.15.5**, **Git**, **Python 3.12.7**, and **pip**.

### 2A. Install Checkov inside a Python Virtual Environment (Recommended)
- **Working directory:** `C:\Users\Udits\OneDrive\Desktop\CloudDeployX`
- **Command:**
  ```powershell
  python -m venv .venv
  .\.venv\Scripts\Activate.ps1
  pip install -r requirements.txt
  checkov --version
  ```
- **Purpose:** Creates an isolated `.venv` inside the project and installs Checkov without modifying your system Python packages.
- **Illustrative expected output:**
  ```text
  3.2.x
  ```
- **What to do if it fails:** If `Activate.ps1` is blocked by execution policy, run `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass` and activate again.

### 2B. Install GitHub CLI (`gh`) — *Optional for local AWS deploy; Required for Step 14 GitHub CI/CD*
- **Working directory:** `C:\Users\Udits\OneDrive\Desktop\CloudDeployX`
- **Command:**
  ```powershell
  winget install --id GitHub.cli -e
  ```
- **Purpose:** Installs the official GitHub CLI (`gh`) to create the repository and set Actions variables from PowerShell.
- **Illustrative expected output:**
  ```text
  Successfully installed GitHub CLI
  ```
- **What to do if it fails:** Close and reopen PowerShell after installation so `PATH` refreshes, then run `gh --version`.

---

## Step 3: Configure AWS CLI (Choose ONE Option Only)

Do **not** modify your existing `default` profile and **never** use root account access keys. Choose **either** Option A (SSO) **or** Option B (IAM User).

### Option A: AWS IAM Identity Center (SSO)
- **Working directory:** `C:\Users\Udits\OneDrive\Desktop\CloudDeployX`
- **Command:**
  ```powershell
  aws configure sso --profile clouddeployx
  ```
- **Purpose:** Configures short-lived SSO credentials under the dedicated `clouddeployx` profile.
- **What to enter:** Your SSO start URL, SSO region, selected AWS account/role, default region `ap-south-1`, output format `json`.
- **Illustrative expected output:**
  ```text
  Successfully logged into Start URL...
  ```
- **What to do if it fails:** Verify your SSO URL with your AWS administrator, or use Option B if your personal account does not use IAM Identity Center.

### Option B: IAM User Access Keys (Non-Root)
- **Working directory:** `C:\Users\Udits\OneDrive\Desktop\CloudDeployX`
- **Command:**
  ```powershell
  aws configure --profile clouddeployx
  ```
- **Purpose:** Saves IAM User credentials under the isolated `clouddeployx` profile.
- **What to enter:**
  - `AWS Access Key ID`: Key generated for your IAM User (see `docs/AWS_CLI_SETUP.md`)
  - `AWS Secret Access Key`: Corresponding secret key (keep private)
  - `Default region name`: `ap-south-1`
  - `Default output format`: `json`
- **Illustrative expected output:** *(Returns cleanly to PowerShell prompt)*
- **What to do if it fails:** Confirm you did not include trailing spaces when pasting keys.

---

## Step 4: Verify AWS Identity, Profile, and Local Prerequisites

- **Working directory:** `C:\Users\Udits\OneDrive\Desktop\CloudDeployX`
- **Command:**
  ```powershell
  aws sts get-caller-identity --profile clouddeployx
  aws configure get region --profile clouddeployx
  .\scripts\setup.ps1
  ```
- **Purpose:** Confirms your AWS Account ID, verifies `ap-south-1`, checks installed tools, and runs local website/automation unit tests.
- **Illustrative expected output:**
  ```text
  {
      "UserId": "AIDAEXAMPLE123456",
      "Account": "123456789012",
      "Arn": "arn:aws:iam::123456789012:user/clouddeployx-admin"
  }
  ap-south-1
  [DONE] Setup check completed.
  ```
- **What to do if it fails:** If `InvalidClientTokenId` appears, repeat Step 3. If SSO expired, run `aws sso login --profile clouddeployx`.

---

## Step 5: Configure Project Variables

- **Working directory:** `C:\Users\Udits\OneDrive\Desktop\CloudDeployX`
- **Command:**
  ```powershell
  Copy-Item terraform\bootstrap\terraform.tfvars.example terraform\bootstrap\terraform.tfvars
  Copy-Item terraform\environments\dev\terraform.tfvars.example terraform\environments\dev\terraform.tfvars
  Copy-Item terraform\environments\staging\terraform.tfvars.example terraform\environments\staging\terraform.tfvars
  Copy-Item terraform\environments\prod\terraform.tfvars.example terraform\environments\prod\terraform.tfvars
  notepad terraform\environments\dev\terraform.tfvars
  ```
- **Purpose:** Creates editable `terraform.tfvars` files (gitignored) from templates.
- **Values to review/edit in `dev`, `staging`, and `prod` `terraform.tfvars`:**
  - `github_org`: Your GitHub username (for example, `"uditsinha"`) — required before Step 14 OIDC works.
  - `github_repo`: `"CloudDeployX"` (or your repository name).
  - `alert_email`: Optional email for CloudWatch/Budget alerts (`""` to disable).
- **Illustrative expected output:** Opens `terraform.tfvars` in Notepad.
- **What to do if it fails:** Ensure you are in the project root directory.

---

## Step 6: Bootstrap Terraform Remote Backend

- **Working directory:** `C:\Users\Udits\OneDrive\Desktop\CloudDeployX`
- **Command:**
  ```powershell
  .\scripts\bootstrap.ps1
  ```
- **Purpose:** Runs `terraform init`, `plan`, and (after you type `yes`) `apply` in `terraform/bootstrap/` to create the encrypted, versioned S3 state bucket (`clouddeployx-tfstate-<account_id>-ap-south-1`) and the GitHub OIDC identity provider, then automatically writes `backend-config.hcl` inside `dev/`, `staging/`, and `prod/`.
- **Illustrative expected output:**
  ```text
  [OK] Wrote ...\terraform\environments\dev\backend-config.hcl
  [OK] Wrote ...\terraform\environments\staging\backend-config.hcl
  [OK] Wrote ...\terraform\environments\prod\backend-config.hcl
  [SUCCESS] Remote state bucket 'clouddeployx-tfstate-123456789012-ap-south-1' is ready!
  ```
- **What to do if it fails:** Confirm your IAM identity has `s3:CreateBucket` and `iam:CreateOpenIDConnectProvider` permissions. If an OIDC provider for `token.actions.githubusercontent.com` already existed in your AWS account, set `create_github_oidc_provider = false` in `terraform/bootstrap/terraform.tfvars` and re-run.

---

## Step 7: Initialize Terraform for All Three Environments

- **Working directory:** `C:\Users\Udits\OneDrive\Desktop\CloudDeployX`
- **Command:**
  ```powershell
  terraform -chdir=terraform\environments\dev init -reconfigure -backend-config=backend-config.hcl
  terraform -chdir=terraform\environments\staging init -reconfigure -backend-config=backend-config.hcl
  terraform -chdir=terraform\environments\prod init -reconfigure -backend-config=backend-config.hcl
  ```
- **Purpose:** Connects each environment to its own remote state key inside the S3 backend bucket with native `use_lockfile = true`.
- **Illustrative expected output:**
  ```text
  Terraform has been successfully initialized!
  ```
- **What to do if it fails:** Ensure Step 6 generated `backend-config.hcl` in each environment folder.

---

## Step 8: Validate Terraform, Format, Security Scan & Plan

- **Working directory:** `C:\Users\Udits\OneDrive\Desktop\CloudDeployX`
- **Command:**
  ```powershell
  terraform fmt -check -recursive terraform
  terraform -chdir=terraform\environments\dev validate
  terraform -chdir=terraform\environments\staging validate
  terraform -chdir=terraform\environments\prod validate
  checkov --config-file .checkov.yml -d terraform
  terraform -chdir=terraform\environments\dev plan
  ```
- **Purpose:** Verifies Terraform formatting, syntax/module wiring, Checkov security compliance, and previews the exact AWS resources before creation.
- **Illustrative expected output:**
  ```text
  Success! The configuration is valid.
  Passed checks: ... Failed checks: 0
  Plan: 18 to add, 0 to change, 0 to destroy.
  ```
- **What to do if it fails:** Run `terraform fmt -recursive terraform` to fix formatting. If `checkov` is not recognized, activate `.venv` (`.\.venv\Scripts\Activate.ps1`).

---

## Step 9: Deploy DEV Infrastructure

- **Working directory:** `C:\Users\Udits\OneDrive\Desktop\CloudDeployX`
- **Command (Recommended Automation Script):**
  ```powershell
  .\scripts\provision.ps1 -Environment dev
  ```
  *(Equivalent manual Terraform command inside `terraform\environments\dev`: `terraform apply`)*
- **Purpose:** Runs format/validate/Checkov/plan for DEV, asks you to type `yes`, provisions DEV S3, CloudFront OAC, IAM OIDC role, and CloudWatch monitoring, and displays live outputs.
- **Illustrative expected output:**
  ```text
  Apply complete! Resources: 18 added, 0 changed, 0 destroyed.
  website_url = "https://d111111abcdef8.cloudfront.net"
  ```
- **What to do if it fails:** Wait if CloudFront creation takes 3–5 minutes; this is normal for AWS CloudFront. Check `docs/TROUBLESHOOTING.md` for permission errors.

---

## Step 10: Deploy DEV Website & Run Health Checks

- **Working directory:** `C:\Users\Udits\OneDrive\Desktop\CloudDeployX`
- **Command:**
  ```powershell
  .\scripts\deploy.ps1 -Environment dev -Version "1.0.0"
  .\scripts\health-check.ps1 -Environment dev
  ```
- **Purpose:** Archives release `1.0.0` in private `/releases/`, syncs `/live/`, invalidates CloudFront, verifies HTTPS `200`, HTTP->HTTPS redirect, CSS/JS/SVG assets, `release-info.json`, and direct S3 `403` denial.
- **Illustrative expected output:**
  ```text
  [PASS] HTTPS GET / -> 200 OK
  [PASS] HTTP -> HTTPS redirect -> 301
  [PASS] Direct S3 public access denied -> 403 AccessDenied (OAC verified)
  [SUCCESS] Deployment rel-20261213-...-local is LIVE and VERIFIED
  ```
- **What to do if it fails:** If a brand-new CloudFront domain returns DNS/TLS timeout, wait 2 minutes for CloudFront DNS propagation and re-run `.\scripts\health-check.ps1 -Environment dev -Retries 6`.

---

## Step 11: Deploy STAGING Infrastructure & Website

> **Cost Check:** Adding STAGING creates a second S3 bucket, CloudFront distribution, and CloudWatch alarm (typically pennies/month for low demo traffic).

- **Working directory:** `C:\Users\Udits\OneDrive\Desktop\CloudDeployX`
- **Command:**
  ```powershell
  .\scripts\provision.ps1 -Environment staging
  .\scripts\deploy.ps1 -Environment staging -Version "1.0.0"
  ```
- **Purpose:** Provisions and deploys the isolated pre-production STAGING environment.
- **Illustrative expected output:**
  ```text
  [SUCCESS] Deployment rel-... is LIVE and VERIFIED at https://d222222abcdef8.cloudfront.net
  ```
- **What to do if it fails:** Verify `terraform\environments\staging\terraform.tfvars` exists and repeat `provision.ps1`.

---

## Step 12: Deploy PROD Infrastructure & Website (Explicit Approval Required)

> **Cost Check:** Adding PROD creates the third isolated S3 bucket, CloudFront distribution, and CloudWatch alarm. Both provisioning and deployment require explicit typed confirmation (`APPLY PROD` and `DEPLOY PROD`).

- **Working directory:** `C:\Users\Udits\OneDrive\Desktop\CloudDeployX`
- **Command:**
  ```powershell
  .\scripts\provision.ps1 -Environment prod
  .\scripts\deploy.ps1 -Environment prod -Version "1.0.0"
  ```
- **Purpose:** Provisions and deploys the hardened PRODUCTION environment (`force_destroy = false`, 90-day version retention, 1-hour edge cache TTL).
- **Illustrative expected output:**
  ```text
  [SUCCESS] Deployment rel-... is LIVE and VERIFIED at https://d333333abcdef8.cloudfront.net
  ```
- **What to do if it fails:** Ensure you typed `APPLY PROD` and `DEPLOY PROD` in uppercase when prompted.

---

## Step 13: Verify All Three Live Environments

- **Working directory:** `C:\Users\Udits\OneDrive\Desktop\CloudDeployX`
- **Command:**
  ```powershell
  .\scripts\status.ps1
  ```
- **Purpose:** Displays all three HTTPS CloudFront URLs, S3 buckets, CloudFront IDs, and current active release IDs.
- **Illustrative expected output:**
  ```text
  --- DEV ---
    Website URL : https://d111111abcdef8.cloudfront.net
    Release ID  : rel-... (STABLE)
  --- STAGING ---
    Website URL : https://d222222abcdef8.cloudfront.net
    Release ID  : rel-... (STABLE)
  --- PROD ---
    Website URL : https://d333333abcdef8.cloudfront.net
    Release ID  : rel-... (STABLE)
  ```
- **What to do if it fails:** Run `.\scripts\health-check.ps1 -Environment <env>` on any environment showing issues.

---

## Step 14: Configure GitHub Repository & OIDC CI/CD (When Ready)

Only run this step when you are ready to push your code to GitHub. Keep the repository **private** unless you explicitly choose `--public`.

- **Working directory:** `C:\Users\Udits\OneDrive\Desktop\CloudDeployX`
- **Commands:**
  ```powershell
  git init -b main
  git add .
  git commit -m "Initial CloudDeployX multi-environment platform"
  gh auth login
  gh repo create CloudDeployX --private --source=. --remote=origin --push
  ```
- **Purpose:** Initializes Git, commits non-secret files (`.gitignore` excludes `terraform.tfvars`, `backend-config.hcl`, `.venv`, and state), authenticates `gh`, and creates a private `CloudDeployX` repository.
- **Create the promotion branches:**
  ```powershell
  git checkout -b release
  git push -u origin release
  git checkout -b dev
  git push -u origin dev
  ```
- **Set GitHub Actions Repository Variables from Terraform Outputs (Zero AWS Secret Keys!):**
  ```powershell
  $devOut = terraform -chdir=terraform\environments\dev output -json | ConvertFrom-Json
  $stgOut = terraform -chdir=terraform\environments\staging output -json | ConvertFrom-Json
  $prdOut = terraform -chdir=terraform\environments\prod output -json | ConvertFrom-Json

  gh variable set AWS_REGION --body "ap-south-1"
  gh variable set DEV_ROLE_ARN --body $devOut.deploy_role_arn.value
  gh variable set DEV_S3_BUCKET --body $devOut.s3_bucket_name.value
  gh variable set DEV_CF_DIST_ID --body $devOut.cloudfront_distribution_id.value
  gh variable set DEV_CF_DOMAIN --body $devOut.cloudfront_domain_name.value

  gh variable set STAGING_ROLE_ARN --body $stgOut.deploy_role_arn.value
  gh variable set STAGING_S3_BUCKET --body $stgOut.s3_bucket_name.value
  gh variable set STAGING_CF_DIST_ID --body $stgOut.cloudfront_distribution_id.value
  gh variable set STAGING_CF_DOMAIN --body $stgOut.cloudfront_domain_name.value

  gh variable set PROD_ROLE_ARN --body $prdOut.deploy_role_arn.value
  gh variable set PROD_S3_BUCKET --body $prdOut.s3_bucket_name.value
  gh variable set PROD_CF_DIST_ID --body $prdOut.cloudfront_distribution_id.value
  gh variable set PROD_CF_DOMAIN --body $prdOut.cloudfront_domain_name.value
  ```
- **Important:** Make sure `github_org` in each `terraform.tfvars` matches your GitHub username (`gh api user -q .login`) and re-apply Terraform if you changed it!
- **What to do if it fails:** If `deploy-prod.yml` does not pause for reviewer approval on a GitHub Free private repo, trigger it manually via `gh workflow run deploy-prod.yml -f version=1.0.1 -f confirm_prod="DEPLOY PROD"`.

---

## Step 15: Test Automated CI/CD Deployment

- **Working directory:** `C:\Users\Udits\OneDrive\Desktop\CloudDeployX`
- **Command:**
  ```powershell
  git checkout dev
  # Make a small text change in website/index.html, then:
  git add website/index.html
  git commit -m "Test automated DEV OIDC deployment"
  git push origin dev
  gh run watch
  ```
- **Purpose:** Triggers `.github/workflows/deploy-dev.yml` automatically via GitHub OIDC and streams live workflow progress.
- **Illustrative expected output:**
  ```text
  ✓ Deploy DEV (GitHub OIDC) completed with conclusion 'success'
  ```
- **What to do if it fails:** View logs with `gh run view --log-failed` and verify `DEV_ROLE_ARN` + `github_org` match.

---

## Step 16: Test Automated Rollback (Controlled DEV Drill)

- **Working directory:** `C:\Users\Udits\OneDrive\Desktop\CloudDeployX`
- **Command:**
  ```powershell
  .\scripts\deploy.ps1 -Environment dev -Version "1.0.1-broken" -SimulateFailure
  ```
- **Purpose:** Safely injects a broken staged release (`js/app.js` omitted) in **DEV only** to prove that automated health checks catch the failure and restore the previous stable release automatically.
- **Illustrative expected output:**
  ```text
  [ALERT] Post-deployment verification FAILED: Asset/page check failed for /js/app.js: HTTP 404
  [AUTO-ROLLBACK] Restoring previous stable release 'rel-...'
  [SUCCESS] Rollback to 'rel-...' verified on https://...
  ```
- **What to do if it fails:** Confirm at least one successful DEV deployment (Step 10) completed first so a previous stable snapshot exists.

---

## Step 17: Test Manual Rollback & Release History

- **Working directory:** `C:\Users\Udits\OneDrive\Desktop\CloudDeployX`
- **Command:**
  ```powershell
  .\scripts\rollback.ps1 -Environment dev -List
  .\scripts\rollback.ps1 -Environment dev
  ```
- **Purpose:** Lists recorded DEV releases and demonstrates manual operator rollback to the prior stable release.
- **Illustrative expected output:**
  ```text
  Current active release: rel-...
  [SUCCESS] Rollback to 'rel-...' verified
  ```
- **What to do if it fails:** Ensure `metadata/release-history.json` has at least two releases (`STABLE` and prior `STABLE`).

---

## Step 18: Monitor Infrastructure via AWS CLI

- **Working directory:** `C:\Users\Udits\OneDrive\Desktop\CloudDeployX`
- **Command:**
  ```powershell
  $devOut = terraform -chdir=terraform\environments\dev output -json | ConvertFrom-Json
  aws s3 ls "s3://$($devOut.s3_bucket_name.value)/releases/" --profile clouddeployx
  aws cloudfront get-distribution --id $devOut.cloudfront_distribution_id.value --query "Distribution.Status" --profile clouddeployx
  aws cloudwatch describe-alarms --alarm-names "clouddeployx-dev-cf-5xx-alarm" --region us-east-1 --profile clouddeployx
  ```
- **Purpose:** Inspects archived S3 release snapshots, CloudFront distribution status, and the CloudWatch 5xx alarm (in `us-east-1`).
- **Illustrative expected output:**
  ```text
  PRE rel-20261213-.../
  "Deployed"
  AlarmName: "clouddeployx-dev-cf-5xx-alarm", StateValue: "OK"
  ```
- **What to do if it fails:** Remember CloudFront CloudWatch metrics and alarms live in `--region us-east-1`, not `ap-south-1`.

---

## Step 19: Cost Management & Billing Hygiene

- **Estimated Cost Categories (No Free-Tier Assumptions):**
  - **S3 Storage & Requests:** Low cents/month for small static HTML/CSS/JS assets and snapshots.
  - **CloudFront Data Transfer & HTTPS Requests:** Pay-per-GB/request; minimal during low-traffic demos.
  - **CloudWatch Logs & 1–3 Alarms/Dashboards:** Minimal/pennies for low log volume.
  - **Eliminated Costs:** Zero NAT Gateways, EC2 instances, RDS databases, KMS CMKs, DynamoDB lock tables, or Route 53 hosted zones.
- **Check current estimated charges via CLI (Cost Explorer must be enabled in AWS Billing Console):**
  ```powershell
  aws billingconductor list-billing-groups --profile clouddeployx 2>$null; Write-Host "Check AWS Console -> Billing -> Cost Explorer & Budgets for live spend."
  ```
- **Optional Budget Alert:** Set `enable_budget_alert = true` and `alert_email = "you@example.com"` in `terraform.tfvars` and re-apply to receive an alert at 80% of \$5/month.

---

## Step 20: Safe Cleanup After Demonstration

Destroy **DEV**, **STAGING**, and **PROD** first. **Preserve the bootstrap state bucket** until all three environments are cleanly destroyed and you have backed up any outputs.

- **Working directory:** `C:\Users\Udits\OneDrive\Desktop\CloudDeployX`
- **Commands:**
  ```powershell
  .\scripts\destroy.ps1 -Environment dev
  .\scripts\destroy.ps1 -Environment staging
  .\scripts\destroy.ps1 -Environment prod
  ```
- **Purpose:** Shows the exact destroy plan for each environment and requires typing `destroy-dev`, `destroy-staging`, and `destroy-prod`.
- **Optional Final Bootstrap State Cleanup (ONLY after all 3 environments are destroyed):**
  1. Empty the state bucket versions if you want to remove the state bucket completely (verify bucket name from `terraform -chdir=terraform\bootstrap output state_bucket_name`).
  2. Run `terraform -chdir=terraform\bootstrap destroy` and review carefully before confirming.
- **What to do if `prod` or `staging` S3 destroy says `BucketNotEmpty`:** Because `force_destroy = false` protects staging/prod from accidental deletion, manually empty `s3://<bucket>` object versions in AWS Console or `aws s3 rm s3://<bucket> --recursive --profile clouddeployx` (plus version markers if needed) only when you truly intend to decommission the environment.
