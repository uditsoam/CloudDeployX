<#
.SYNOPSIS
    Validates, security-scans, plans, and provisions Terraform infrastructure
    for a single CloudDeployX environment (dev, staging, or prod).
#>
[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)]
    [ValidateSet("dev", "staging", "prod")]
    [string]$Environment,

    [string]$Profile = "clouddeployx",
    [switch]$SkipCheckov
)

. "$PSScriptRoot\common.ps1"

Write-Banner -Title "CloudDeployX :: Provision Infrastructure ($($Environment.ToUpper()))"

Assert-CommandExists -Name "terraform" | Out-Null
Assert-AwsAuthenticated -Profile $Profile | Out-Null

$envDir = Join-Path $script:ProjectRoot "terraform\environments\$Environment"
$backendFile = Join-Path $envDir "backend-config.hcl"
$tfvarsFile = Join-Path $envDir "terraform.tfvars"
$tfvarsExample = Join-Path $envDir "terraform.tfvars.example"

if (-not (Test-Path $backendFile)) {
    throw "Missing $backendFile. Run .\scripts\bootstrap.ps1 first."
}
if (-not (Test-Path $tfvarsFile) -and (Test-Path $tfvarsExample)) {
    Copy-Item $tfvarsExample $tfvarsFile
    Write-Host "[INFO] Created $tfvarsFile from example." -ForegroundColor Cyan
}

Write-Host "[1/5] Checking Terraform formatting..." -ForegroundColor Yellow
Invoke-CheckedCommand -Executable "terraform" -Arguments @("fmt", "-check", "-recursive") -WorkingDirectory (Join-Path $script:ProjectRoot "terraform")

Write-Host "[2/5] Initializing Terraform remote backend for $Environment..." -ForegroundColor Yellow
Invoke-CheckedCommand -Executable "terraform" -Arguments @("init", "-reconfigure", "-backend-config=backend-config.hcl") -WorkingDirectory $envDir

Write-Host "[3/5] Validating Terraform configuration..." -ForegroundColor Yellow
Invoke-CheckedCommand -Executable "terraform" -Arguments @("validate") -WorkingDirectory $envDir

if (-not $SkipCheckov) {
    $checkovRunner = Resolve-CheckovRunner
    if ($checkovRunner) {
        Write-Host "[4/5] Running Checkov security scan..." -ForegroundColor Yellow
        Invoke-Checkov -Arguments @("--config-file", ".checkov.yml", "-d", "terraform") -WorkingDirectory $script:ProjectRoot
    }
    else {
        Write-Host "[4/5] Checkov not found; skipping local scan (use .venv to enable security gate)." -ForegroundColor Yellow
    }
}
else {
    Write-Host "[4/5] Checkov scan skipped via -SkipCheckov." -ForegroundColor Yellow
}

Write-Host "[5/5] Generating Terraform plan..." -ForegroundColor Yellow
Invoke-CheckedCommand -Executable "terraform" -Arguments @("plan", "-var=aws_profile=$Profile", "-out=env.tfplan") -WorkingDirectory $envDir

$confirmToken = if ($Environment -eq "prod") { "APPLY PROD" } else { "yes" }
$approved = Confirm-Action -PromptText "Review the Terraform plan for '$Environment' above. Apply changes?" -ExpectedInput $confirmToken
if (-not $approved) {
    Remove-Item (Join-Path $envDir "env.tfplan") -ErrorAction SilentlyContinue
    exit 1
}

try {
    Invoke-CheckedCommand -Executable "terraform" -Arguments @("apply", "env.tfplan") -WorkingDirectory $envDir
}
finally {
    Remove-Item (Join-Path $envDir "env.tfplan") -ErrorAction SilentlyContinue
}

Write-Host "`n[OUTPUTS] Current $Environment endpoints:" -ForegroundColor Green
Invoke-CheckedCommand -Executable "terraform" -Arguments @("output") -WorkingDirectory $envDir
