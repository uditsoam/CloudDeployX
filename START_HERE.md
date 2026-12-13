# START HERE — CloudDeployX Quick-Start Guide

Welcome to **CloudDeployX**. This quick-start gives you the shortest path to deploy the **DEV** environment first on Windows 11 (PowerShell 5.1).

For the complete 20-step guide covering **STAGING**, **PROD**, **GitHub Actions OIDC**, **Rollback Testing**, **Monitoring**, and **Cleanup**, open [COMMANDS.md](./COMMANDS.md).

---

## 1. Prerequisites Check

Open **Windows PowerShell** and navigate to the project:

```powershell
cd "C:\Users\Udits\OneDrive\Desktop\CloudDeployX"
```

Run the built-in prerequisite & local unit test check:

```powershell
.\scripts\setup.ps1 -SkipAwsCheck
```

*(Optional tools for later: GitHub CLI `gh` and Checkov inside `.venv` — install instructions are in [COMMANDS.md](./COMMANDS.md) Step 2.)*

---

## 2. Configure AWS Authentication (Choose ONE Option)

CloudDeployX uses a dedicated AWS CLI profile named **`clouddeployx`** (region `ap-south-1`), leaving your existing `default` profile untouched.

- **Option A — AWS IAM Identity Center (SSO):**
  ```powershell
  aws configure sso --profile clouddeployx
  ```
- **Option B — IAM User Access Keys (Non-Root):**
  ```powershell
  aws configure --profile clouddeployx
  ```
  Enter your IAM Access Key ID, Secret Access Key, region `ap-south-1`, and output `json`.

Verify authentication works:
```powershell
aws sts get-caller-identity --profile clouddeployx
```

---

## 3. Minimal DEV-First Deployment Path

1. **Bootstrap the Terraform S3 Remote State Bucket** (asks your approval before creating AWS resources):
   ```powershell
   .\scripts\bootstrap.ps1
   ```
2. **Edit DEV configuration** (`terraform\environments\dev\terraform.tfvars`) if you want to set your `github_org` (you can leave the default placeholder if deploying locally without GitHub first).
3. **Provision DEV infrastructure** (runs `fmt`, `init`, `validate`, optional Checkov, `plan`, and asks approval):
   ```powershell
   .\scripts\provision.ps1 -Environment dev
   ```
4. **Deploy the website to DEV & run automated health checks:**
   ```powershell
   .\scripts\deploy.ps1 -Environment dev -Version "1.0.0"
   ```
5. **View your live DEV HTTPS URL:**
   ```powershell
   .\scripts\status.ps1
   ```
6. **Test automated self-healing rollback safely in DEV:**
   ```powershell
   .\scripts\deploy.ps1 -Environment dev -Version "1.0.1-broken" -SimulateFailure
   ```

---

## Next Steps

Follow [COMMANDS.md](./COMMANDS.md) from Step 1 to Step 20 to deploy **STAGING** and **PROD**, connect **GitHub Actions OIDC**, inspect **CloudWatch**, and safely clean up resources afterward.
