# AWS CLI v2 Authentication & IAM Setup Guide

CloudDeployX uses a dedicated AWS CLI profile named **`clouddeployx`** in region **`ap-south-1`** so your existing `default` profile is never overwritten.

> **Security Rules:**
> - Never use AWS **root account** access keys.
> - Never paste AWS Secret Access Keys into chat, scripts, or Git.
> - Choose **either** Option A (SSO) **or** Option B (IAM User) — do **not** run both.

---

## Option A: AWS IAM Identity Center / SSO (Recommended)

If your AWS organization or lab provides AWS IAM Identity Center (SSO):

```powershell
aws configure sso --profile clouddeployx
```

1. Enter your **SSO start URL** and **SSO region**.
2. Complete login in the browser window that opens.
3. Select your AWS account and permission set.
4. Set **CLI default client Region**: `ap-south-1`
5. Set **CLI default output format**: `json`

For future sessions when temporary SSO tokens expire, refresh with:

```powershell
aws sso login --profile clouddeployx
```

---

## Option B: IAM User Access Keys (Standard Educational Account)

If you are using a standard personal AWS account without IAM Identity Center:

1. Sign in to the AWS Console as root **only to create an administrative/DevOps IAM User** (do not create access keys on the root user).
2. Create an IAM User (for example, `clouddeployx-admin`) with permissions to provision S3, CloudFront, IAM, CloudWatch, and Budgets.
3. Generate an **Access Key (CLI)** for that IAM User.
4. Configure the dedicated profile in PowerShell:

```powershell
aws configure --profile clouddeployx
```

Enter when prompted:
- **AWS Access Key ID:** `<your IAM user access key>`
- **AWS Secret Access Key:** `<your IAM user secret key>`
- **Default region name:** `ap-south-1`
- **Default output format:** `json`

---

## Verify Identity & Region

Run this command after completing Option A or Option B:

```powershell
aws sts get-caller-identity --profile clouddeployx
aws configure get region --profile clouddeployx
```

Expected result:
- Your 12-digit AWS Account ID and IAM User/Role ARN are printed.
- Region returns `ap-south-1`.

---

## Separation of Duties: Provisioner vs. CI/CD Deployer

CloudDeployX strictly separates:
1. **Human / Bootstrap Provisioner Permissions** (used locally by Terraform to create buckets, distributions, and IAM roles).
2. **GitHub Actions OIDC Deployment Role** (`clouddeployx-<env>-github-deploy-role`), which has **NO** `AdministratorAccess` and can **only** sync objects to that environment's S3 bucket and create CloudFront invalidations.

### Minimal Provisioner IAM Policy Reference (If Creating a Dedicated IAM User)

> Note: Attaching IAM policies via CLI requires an existing authenticated identity that already holds `iam:CreatePolicy` / `iam:AttachUserPolicy` permissions.

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Sid": "CloudDeployXProvisioning",
      "Effect": "Allow",
      "Action": [
        "s3:*",
        "cloudfront:*",
        "iam:CreateRole",
        "iam:DeleteRole",
        "iam:GetRole",
        "iam:PutRolePolicy",
        "iam:DeleteRolePolicy",
        "iam:GetRolePolicy",
        "iam:ListRolePolicies",
        "iam:ListAttachedRolePolicies",
        "iam:ListInstanceProfilesForRole",
        "iam:TagRole",
        "iam:UpdateAssumeRolePolicy",
        "iam:CreateOpenIDConnectProvider",
        "iam:GetOpenIDConnectProvider",
        "iam:DeleteOpenIDConnectProvider",
        "iam:TagOpenIDConnectProvider",
        "logs:*",
        "cloudwatch:*",
        "sns:*",
        "budgets:*"
      ],
      "Resource": "*"
    }
  ]
}
```
