<#
.SYNOPSIS
    Deploys the CloudDeployX website to dev, staging, or prod with private S3
    release archiving, GitHub Pages / CloudFront delivery, health checks, and
    automatic rollback on failure.
#>
[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)]
    [ValidateSet("dev", "staging", "prod")]
    [string]$Environment,

    [string]$Version = "1.0.0",
    [string]$Profile = "clouddeployx",
    [string]$Region = "ap-south-1",
    [switch]$SimulateFailure,
    [switch]$NoPagesPush,
    [switch]$SkipHealthCheck
)

. "$PSScriptRoot\common.ps1"

Write-Banner -Title "CloudDeployX :: Website Deployment ($($Environment.ToUpper()))"

Assert-CommandExists -Name "python" | Out-Null
Assert-CommandExists -Name "terraform" | Out-Null
Assert-AwsAuthenticated -Profile $Profile | Out-Null

if ($SimulateFailure -and $Environment -ne "dev") {
    throw "-SimulateFailure is only permitted in the 'dev' environment."
}

if ($Environment -eq "prod") {
    $approved = Confirm-Action -PromptText "You are about to deploy to PRODUCTION. Confirm deployment?" -ExpectedInput "DEPLOY PROD"
    if (-not $approved) {
        exit 1
    }
}

$argsList = @(
    "automation\deploy.py",
    "--env", $Environment,
    "--version", $Version,
    "--profile", $Profile,
    "--region", $Region
)

if ($SimulateFailure) {
    $argsList += "--simulate-failure"
}
if ($NoPagesPush) {
    $argsList += "--no-pages-push"
}
if ($SkipHealthCheck) {
    $argsList += "--skip-health-check"
}

Invoke-CheckedCommand -Executable "python" -Arguments $argsList
