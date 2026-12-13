# CloudDeployX — Emergency Demo Execution Guide (`EMERGENCY_RUN.md`)

> **Why This Guide Exists:**  
> Your AWS account is currently blocked from creating CloudFront distributions (`HTTP 403` pending AWS account verification).  
> To get **all three environments (`DEV`, `STAGING`, `PROD`)**, **private AWS S3 release storage**, **GitHub Actions OIDC**, **automated health checks**, and **self-healing rollback** live for your college demonstration in under 30 minutes, CloudDeployX now defaults to **`hosting_mode = "github_pages"`** as a temporary CDN substitute while preserving your existing AWS resources and CloudFront Terraform code for future use.

---

## Pre-Flight Check: What You Already Have

- Bootstrap S3 remote state bucket + GitHub OIDC provider: **Already created**
- `DEV` private S3 bucket, IAM OIDC role (`clouddeployx-dev-github-deploy-role`), CloudWatch log group, and CloudFront OAC/cache policy objects: **Already in `DEV` Terraform state**
- `github_org = "uditsoam"` and `github_repo = "CloudDeployX"`: **Already set in `dev`, `staging`, and `prod` `terraform.tfvars`**

> **Important:** Do **NOT** run `terraform destroy`. Your `DEV` plan adds only 2 missing policies (`0 to change, 0 to destroy`).

---

## Step 1: Open Project Root in Windows PowerShell 5.1

```powershell
cd "C:\Users\Udits\OneDrive\Desktop\CloudDeployX"
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
```

Verify AWS identity:
```powershell
aws sts get-caller-identity --profile clouddeployx
```

---

## Step 2: Run Local Validation Tests

```powershell
.\scripts\setup.ps1
```
Confirm all 7 unit/website tests pass and your AWS account identity prints cleanly.

---

## Step 3: Apply Non-Destructive Fallback Policies to DEV

Review and apply `DEV` (adds only the S3 TLS-only policy and S3-scoped IAM role policy; destroys **0** resources):

```powershell
.\scripts\provision.ps1 -Environment dev
```
When prompted, type `yes`.

---

## Step 4: Provision STAGING & PROD Infrastructure (`github_pages` Mode)

Initialize and provision **STAGING** (creates private S3 bucket, OIDC deploy role, CloudWatch log group — skips CloudFront distribution):

```powershell
.\scripts\provision.ps1 -Environment staging
```
Type `yes` when prompted.

Initialize and provision **PROD**:

```powershell
.\scripts\provision.ps1 -Environment prod
```
Type `APPLY PROD` when prompted.

---

## Step 5: Verify Ignored Sensitive Files Before Creating GitHub Repo

> **CRITICAL FOR PUBLIC REPOSITORY:** GitHub Free requires a **public** repository for GitHub Pages. Verify that **no** Terraform state, `.tfvars`, `backend-config.hcl`, or credentials will be committed!

Initialize Git on branch `main`:
```powershell
git init -b main
git status --short
```
**Check the `git status --short` output carefully!** Confirm you do **NOT** see:
- `*.tfstate` or `*.tfstate.backup`
- `terraform.tfvars` (only `terraform.tfvars.example` should appear)
- `backend-config.hcl` (only `backend-config.hcl.example` should appear)
- `.venv/` or `*.bak`

---

## Step 6: Create Public GitHub Repository & Push Branches

First install GitHub CLI (`gh`) if not installed yet, or create the public repo `CloudDeployX` on GitHub under `uditsoam` and push via standard Git:

### Option A: Using GitHub CLI (`gh`)
```powershell
winget install --id GitHub.cli -e
# Reopen PowerShell if 'gh' is not recognized yet, then:
gh auth login
git add .
git commit -m "CloudDeployX multi-environment S3 + GitHub Pages fallback platform"
gh repo create uditsoam/CloudDeployX --public --source=. --remote=origin --push
```

### Option B: Without `gh` (Using GitHub Web UI + `git push`)
1. On GitHub.com, click **New repository** -> name: `CloudDeployX` -> **Public** -> **Create repository** (empty, no README/gitignore).
2. Run:
```powershell
git add .
git commit -m "CloudDeployX multi-environment S3 + GitHub Pages fallback platform"
git remote add origin https://github.com/uditsoam/CloudDeployX.git
git push -u origin main
```

Now create and push the `release` (STAGING) and `dev` (DEV) branches:
```powershell
git checkout -b release
git push -u origin release
git checkout -b dev
git push -u origin dev
```

---

## Step 7: Deploy DEV, STAGING, and PROD (Creates `gh-pages` Branch & Archives to Private S3)

Deploy each environment from PowerShell — this archives immutable releases into your **private S3 buckets**, updates `/live/`, creates/updates `/dev/`, `/staging/`, and `/prod/` on the `gh-pages` branch, and prepares GitHub Pages!

> **Note for the VERY FIRST run before GitHub Pages is turned on in Repo Settings:**  
> Pass `-SkipHealthCheck` on the first run so `gh-pages` is pushed first; then enable GitHub Pages in Step 8; then run `.\scripts\health-check.ps1`!

```powershell
.\scripts\deploy.ps1 -Environment dev -Version "1.0.0" -SkipHealthCheck
.\scripts\deploy.ps1 -Environment staging -Version "1.0.0" -SkipHealthCheck
.\scripts\deploy.ps1 -Environment prod -Version "1.0.0" -SkipHealthCheck
```
*(Type `DEPLOY PROD` when prompted for production.)*

---

## Step 8: Enable GitHub Pages on Branch `gh-pages`

1. Open `https://github.com/uditsoam/CloudDeployX/settings/pages`
2. Under **Build and deployment -> Source**, choose **Deploy from a branch**.
3. Select Branch: **`gh-pages`** and Folder: **`/ (root)`**, then click **Save**.
4. Wait ~60 seconds, then verify all 3 environments + portal are live and S3 is private:

```powershell
.\scripts\health-check.ps1 -Environment dev
.\scripts\health-check.ps1 -Environment staging
.\scripts\health-check.ps1 -Environment prod
.\scripts\status.ps1
```

Your live URLs:
- **Portal:** `https://uditsoam.github.io/CloudDeployX/`
- **DEV:** `https://uditsoam.github.io/CloudDeployX/dev/`
- **STAGING:** `https://uditsoam.github.io/CloudDeployX/staging/`
- **PROD:** `https://uditsoam.github.io/CloudDeployX/prod/`

---

## Step 9: Configure GitHub Actions OIDC Variables (Zero AWS Secret Keys!)

Add these **Variables** (NOT Secrets!) under **GitHub Repo -> Settings -> Secrets and variables -> Actions -> Variables** (or run via `gh`):

First print the exact values from Terraform:
```powershell
foreach ($e in @("dev","staging","prod")) {
    Write-Host "`n=== $($e.ToUpper()) ===" -ForegroundColor Cyan
    terraform -chdir="terraform\environments\$e" output
}
```

If using `gh`, set all variables automatically:
```powershell
$devOut = terraform -chdir="terraform\environments\dev" output -json | ConvertFrom-Json
$stgOut = terraform -chdir="terraform\environments\staging" output -json | ConvertFrom-Json
$prdOut = terraform -chdir="terraform\environments\prod" output -json | ConvertFrom-Json

gh variable set AWS_REGION --body "ap-south-1"
gh variable set HOSTING_MODE --body "github_pages"

gh variable set DEV_ROLE_ARN --body $devOut.deploy_role_arn.value
gh variable set DEV_S3_BUCKET --body $devOut.s3_bucket_name.value
gh variable set DEV_WEBSITE_URL --body $devOut.website_url.value

gh variable set STAGING_ROLE_ARN --body $stgOut.deploy_role_arn.value
gh variable set STAGING_S3_BUCKET --body $stgOut.s3_bucket_name.value
gh variable set STAGING_WEBSITE_URL --body $stgOut.website_url.value

gh variable set PROD_ROLE_ARN --body $prdOut.deploy_role_arn.value
gh variable set PROD_S3_BUCKET --body $prdOut.s3_bucket_name.value
gh variable set PROD_WEBSITE_URL --body $prdOut.website_url.value
```

*(Also create GitHub Environments `dev`, `staging`, and `prod` under **Settings -> Environments** so OIDC `:environment:<env>` matches and `prod` can enforce reviewers if on a public repo!)*

---

## Step 10: Demonstrate Automated CI/CD & Self-Healing Rollback

### 10A. Live CI/CD Push Demo (`dev` branch -> GitHub OIDC -> S3 + GitHub Pages)
```powershell
git checkout dev
# Make a small visible edit to website/index.html, then:
git add website/index.html
git commit -m "Demo automated OIDC deployment to DEV"
git push origin dev
```
Open **GitHub -> Actions -> Deploy DEV** to show OIDC login, tests, S3 archiving, `gh-pages` publish, and health checks passing!

### 10B. Controlled DEV Failure + Automated Rollback Demo
```powershell
.\scripts\deploy.ps1 -Environment dev -Version "1.0.1-broken" -SimulateFailure
```
This stages a broken release without `js/app.js`, detects the 404 during live health verification, **automatically restores the previous stable release from private S3**, republishes `gh-pages/dev/`, and verifies recovery!

### 10C. Release History & Manual Rollback Demo
```powershell
.\scripts\rollback.ps1 -Environment dev -List
.\scripts\rollback.ps1 -Environment dev
```

---

## Returning to Original CloudFront OAC Mode Later

Once AWS Support completes your CloudFront account verification, simply set `hosting_mode = "cloudfront"` in `terraform/environments/{dev,staging,prod}/terraform.tfvars`, run `.\scripts\provision.ps1 -Environment <env>`, and set GitHub variable `HOSTING_MODE = "cloudfront"` (plus `*_CF_DIST_ID` and `*_CF_DOMAIN`). Zero code rewrites required.
