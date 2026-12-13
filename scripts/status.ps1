<#
.SYNOPSIS
    Displays live infrastructure outputs and current release status across DEV, STAGING, and PROD.
#>
[CmdletBinding()]
param(
    [string]$Profile = "clouddeployx"
)

. "$PSScriptRoot\common.ps1"

Write-Banner -Title "CloudDeployX :: Multi-Environment Status Overview"

Assert-AwsAuthenticated -Profile $Profile | Out-Null

foreach ($envName in @("dev", "staging", "prod")) {
    $envDir = Join-Path $script:ProjectRoot "terraform\environments\$envName"
    Write-Host "`n--- $($envName.ToUpper()) ---" -ForegroundColor Cyan

    if (-not (Test-Path (Join-Path $envDir ".terraform"))) {
        Write-Host "  Terraform not initialized yet." -ForegroundColor DarkGray
        continue
    }

    Push-Location $envDir
    try {
        $outJson = & terraform output -json 2>$null
        if ($LASTEXITCODE -ne 0 -or [string]::IsNullOrWhiteSpace($outJson) -or $outJson.Trim() -eq "{}") {
            Write-Host "  No provisioned resources found in state." -ForegroundColor DarkGray
            continue
        }
        $outputs = $outJson | ConvertFrom-Json
    }
    finally {
        Pop-Location
    }

    $mode = if ($outputs.hosting_mode) { $outputs.hosting_mode.value } else { "github_pages" }
    $bucket = $outputs.s3_bucket_name.value
    $distId = if ($outputs.cloudfront_distribution_id) { $outputs.cloudfront_distribution_id.value } else { "" }
    $url = $outputs.website_url.value

    Write-Host "  Hosting Mode: $mode" -ForegroundColor Magenta
    Write-Host "  Website URL : $url" -ForegroundColor Green
    Write-Host "  S3 Bucket   : $bucket"
    if (-not [string]::IsNullOrWhiteSpace($distId)) {
        Write-Host "  CloudFront  : $distId"
    }

    $tempFile = [System.IO.Path]::GetTempFileName()
    try {
        & aws s3 cp "s3://$bucket/metadata/current-release.json" $tempFile --profile $Profile --quiet 2>$null
        if ($LASTEXITCODE -eq 0) {
            $rel = Get-Content $tempFile -Raw | ConvertFrom-Json
            Write-Host "  Release ID  : $($rel.release_id) ($($rel.status)) @ $($rel.deployed_at)" -ForegroundColor Yellow
        }
        else {
            Write-Host "  Release ID  : Not deployed yet" -ForegroundColor DarkGray
        }
    }
    finally {
        Remove-Item $tempFile -ErrorAction SilentlyContinue
    }
}
