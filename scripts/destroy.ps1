<#
.SYNOPSIS
    Safely destroys Terraform resources for a single environment after showing
    the destroy plan and requiring explicit confirmation. Never deletes the
    shared remote state bucket.
#>
[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)]
    [ValidateSet("dev", "staging", "prod")]
    [string]$Environment,

    [string]$Profile = "clouddeployx"
)

. "$PSScriptRoot\common.ps1"

Write-Banner -Title "CloudDeployX :: Safe Environment Destroy ($($Environment.ToUpper()))"

Assert-CommandExists -Name "terraform" | Out-Null
Assert-AwsAuthenticated -Profile $Profile | Out-Null

$envDir = Join-Path $script:ProjectRoot "terraform\environments\$Environment"
$backendFile = Join-Path $envDir "backend-config.hcl"
if (-not (Test-Path $backendFile)) {
    throw "Missing $backendFile. Environment may not be initialized."
}

Write-Host "[1/2] Generating destroy plan (nothing deleted yet)..." -ForegroundColor Yellow
Invoke-CheckedCommand -Executable "terraform" -Arguments @("init", "-reconfigure", "-backend-config=backend-config.hcl") -WorkingDirectory $envDir
Invoke-CheckedCommand -Executable "terraform" -Arguments @("plan", "-destroy", "-var=aws_profile=$Profile", "-out=destroy.tfplan") -WorkingDirectory $envDir

$expected = "destroy-$Environment"
$approved = Confirm-Action -PromptText "WARNING: All AWS resources shown above for '$Environment' will be permanently deleted." -ExpectedInput $expected
if (-not $approved) {
    Remove-Item (Join-Path $envDir "destroy.tfplan") -ErrorAction SilentlyContinue
    exit 1
}

Write-Host "[2/2] Destroying $Environment resources..." -ForegroundColor Red
try {
    Invoke-CheckedCommand -Executable "terraform" -Arguments @("apply", "destroy.tfplan") -WorkingDirectory $envDir
}
finally {
    Remove-Item (Join-Path $envDir "destroy.tfplan") -ErrorAction SilentlyContinue
}

Write-Host "`n[DONE] Environment '$Environment' destroyed. Shared Terraform state bucket was preserved." -ForegroundColor Green
