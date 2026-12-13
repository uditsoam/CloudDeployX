<#
.SYNOPSIS
    Bootstraps the Terraform S3 remote state bucket & GitHub OIDC provider,
    then generates backend-config.hcl for dev, staging, and prod.
#>
[CmdletBinding()]
param(
    [string]$Profile = "clouddeployx",
    [string]$Region = "ap-south-1"
)

. "$PSScriptRoot\common.ps1"

Write-Banner -Title "CloudDeployX :: Terraform Remote State Bootstrap"

Assert-CommandExists -Name "terraform" | Out-Null
Assert-AwsAuthenticated -Profile $Profile | Out-Null

$bootstrapDir = Join-Path $script:ProjectRoot "terraform\bootstrap"
$tfvarsFile = Join-Path $bootstrapDir "terraform.tfvars"
$tfvarsExample = Join-Path $bootstrapDir "terraform.tfvars.example"

if (-not (Test-Path $tfvarsFile) -and (Test-Path $tfvarsExample)) {
    Copy-Item $tfvarsExample $tfvarsFile
    Write-Host "[INFO] Created terraform/bootstrap/terraform.tfvars from example." -ForegroundColor Cyan
}

Write-Host "[1/4] Initializing bootstrap Terraform configuration..." -ForegroundColor Yellow
Invoke-CheckedCommand -Executable "terraform" -Arguments @("init") -WorkingDirectory $bootstrapDir

Write-Host "[2/4] Generating bootstrap execution plan..." -ForegroundColor Yellow
Invoke-CheckedCommand -Executable "terraform" -Arguments @("plan", "-var=aws_profile=$Profile", "-var=aws_region=$Region", "-out=bootstrap.tfplan") -WorkingDirectory $bootstrapDir

$approved = Confirm-Action -PromptText "Review the bootstrap plan above. Apply to create the remote state S3 bucket and OIDC provider?"
if (-not $approved) {
    Remove-Item (Join-Path $bootstrapDir "bootstrap.tfplan") -ErrorAction SilentlyContinue
    exit 1
}

Write-Host "[3/4] Applying bootstrap infrastructure..." -ForegroundColor Yellow
try {
    Invoke-CheckedCommand -Executable "terraform" -Arguments @("apply", "bootstrap.tfplan") -WorkingDirectory $bootstrapDir
}
finally {
    Remove-Item (Join-Path $bootstrapDir "bootstrap.tfplan") -ErrorAction SilentlyContinue
}

Write-Host "[4/4] Reading outputs and writing environment backend-config.hcl files..." -ForegroundColor Yellow
Push-Location $bootstrapDir
try {
    $outJson = & terraform output -json
    if ($LASTEXITCODE -ne 0) {
        throw "Failed to read bootstrap Terraform outputs."
    }
    $outputs = $outJson | ConvertFrom-Json
}
finally {
    Pop-Location
}

$stateBucket = $outputs.state_bucket_name.value
$stateRegion = $outputs.state_bucket_region.value

foreach ($envName in @("dev", "staging", "prod")) {
    $envDir = Join-Path $script:ProjectRoot "terraform\environments\$envName"
    $backendFile = Join-Path $envDir "backend-config.hcl"
    $backendContent = @"
bucket       = "$stateBucket"
key          = "environments/$envName/terraform.tfstate"
region       = "$stateRegion"
encrypt      = true
use_lockfile = true
profile      = "$Profile"
"@
    Set-Content -Path $backendFile -Value $backendContent -Encoding UTF8
    Write-Host "[OK] Wrote $backendFile" -ForegroundColor Green

    $envVars = Join-Path $envDir "terraform.tfvars"
    $envExample = Join-Path $envDir "terraform.tfvars.example"
    if (-not (Test-Path $envVars) -and (Test-Path $envExample)) {
        Copy-Item $envExample $envVars
        Write-Host "[INFO] Created $envVars from example (update github_org before provisioning)." -ForegroundColor Cyan
    }
}

Write-Host "`n[SUCCESS] Remote state bucket '$stateBucket' is ready!" -ForegroundColor Green
