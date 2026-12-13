# Intelligent Release & Rollback Guide

## 1. Why S3 Versioning Alone Is Not Application Rollback

S3 Object Versioning tracks individual file revisions, **not atomic multi-file website releases**. Restoring 20 files one by one via object version IDs leaves inconsistent intermediate states, fails to remove newly added broken files, and does not maintain release metadata or CloudFront cache synchronization.

CloudDeployX solves this with **explicit atomic release management**:
- Full immutable snapshots stored at `s3://<bucket>/releases/<release_id>/`
- Active serving root at `s3://<bucket>/live/` (the only prefix CloudFront OAC can read)
- Release ledger at `s3://<bucket>/metadata/release-history.json`
- Active pointer at `s3://<bucket>/metadata/current-release.json`
- Concurrency lock at `s3://<bucket>/metadata/.deploy.lock`

## 2. Automated Rollback Decision Pipeline

When `.\scripts\deploy.ps1 -Environment dev` (or CI/CD) runs:
1. Validates website files (`index.html`, `css/style.css`, `js/app.js`, etc.).
2. Acquires the S3 deployment lock.
3. Archives the complete release bundle into `/releases/<release_id>/`.
4. Syncs the release to `/live/` with `--delete`.
5. Invalidates CloudFront (`/*`) and waits for completion.
6. Runs `automation/health_check.py` (HTTPS 200, HTTP->HTTPS redirect, CSS/JS/SVG assets, HTML content, `release-info.json` ID match, HSTS/nosniff headers, and S3 direct 403 block).
7. **On failure:**
   - Records `FAILED` in `release-history.json`.
   - Checks `previous_release_id`.
   - Syncs `/releases/<previous_release_id>/` -> `/live/` with `--delete` (removing broken release files).
   - Invalidates CloudFront and re-runs health checks.
   - Marks recovery `ROLLED_BACK_STABLE` and returns exit code `1` for the failed deployment.

## 3. Controlled DEV Failure Drill

First deploy a healthy release to DEV so a stable baseline exists:
```powershell
.\scripts\deploy.ps1 -Environment dev -Version "1.0.0"
```

Next, run a controlled failure deployment in DEV (omits `js/app.js` in the staged bundle):
```powershell
.\scripts\deploy.ps1 -Environment dev -Version "1.0.1-broken" -SimulateFailure
```
Observe `health_check.py` detect missing `/js/app.js`, trigger auto-rollback to `1.0.0`, invalidate CloudFront, and verify DEV stays online!

## 4. Manual Rollback Commands

List release history:
```powershell
.\scripts\rollback.ps1 -Environment dev -List
```

Roll back to the previous stable release automatically:
```powershell
.\scripts\rollback.ps1 -Environment dev
```

Roll back to a specific release ID:
```powershell
.\scripts\rollback.ps1 -Environment prod -TargetRelease "rel-20261213-023000-abc1234"
```
