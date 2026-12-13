<#
.SYNOPSIS
    Sequentially deploys CloudDeployX across DEV, STAGING, and PROD.
#>
[CmdletBinding()]
param(
    [string]$Version = "1.0.0",
    [string]$Profile = "clouddeployx",
    [string]$Region = "ap-south-1"
)

. "$PSScriptRoot\common.ps1"

Write-Banner -Title "CloudDeployX :: Multi-Environment Promotion (DEV -> STAGING -> PROD)"

foreach ($envName in @("dev", "staging", "prod")) {
    & "$PSScriptRoot\deploy.ps1" -Environment $envName -Version $Version -Profile $Profile -Region $Region
    if ($LASTEXITCODE -ne 0) {
        throw "Multi-environment promotion halted at '$envName'."
    }
}

Write-Host "`n[SUCCESS] All environments deployed and verified." -ForegroundColor Green
