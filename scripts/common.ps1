# ==============================================================================
# CloudDeployX - Shared PowerShell 5.1 Helpers
# ==============================================================================

$ErrorActionPreference = "Stop"

$script:ProjectRoot = Split-Path -Parent $PSScriptRoot

function Write-Banner {
    param([Parameter(Mandatory = $true)][string]$Title)
    Write-Host ""
    Write-Host "==================================================================" -ForegroundColor Cyan
    Write-Host "  $Title" -ForegroundColor Cyan
    Write-Host "==================================================================" -ForegroundColor Cyan
}

function Assert-CommandExists {
    param([Parameter(Mandatory = $true)][string]$Name)
    $cmd = Get-Command $Name -ErrorAction SilentlyContinue
    if (-not $cmd) {
        throw "Required tool '$Name' was not found in PATH. See COMMANDS.md Step 2."
    }
    return $cmd.Source
}

function Invoke-CheckedCommand {
    param(
        [Parameter(Mandatory = $true)][string]$Executable,
        [Parameter(Mandatory = $true)][string[]]$Arguments,
        [string]$WorkingDirectory = $script:ProjectRoot
    )
    Push-Location $WorkingDirectory
    try {
        & $Executable @Arguments
        if ($LASTEXITCODE -ne 0) {
            throw "Command failed with exit code ${LASTEXITCODE}: $Executable $($Arguments -join ' ')"
        }
    }
    finally {
        Pop-Location
    }
}

function Assert-AwsAuthenticated {
    param([string]$Profile = "clouddeployx")
    Assert-CommandExists -Name "aws" | Out-Null
    Write-Host "[AWS] Verifying caller identity using profile '$Profile'..." -ForegroundColor Yellow
    $output = & aws sts get-caller-identity --profile $Profile --output json 2>&1
    if ($LASTEXITCODE -ne 0) {
        throw "AWS authentication check failed for profile '$Profile'. Details:`n$output`nRun 'aws configure --profile $Profile' or 'aws configure sso --profile $Profile' first."
    }
    $identity = $output | ConvertFrom-Json
    Write-Host "[AWS] Authenticated Account: $($identity.Account) | ARN: $($identity.Arn)" -ForegroundColor Green
    return $identity
}

function Resolve-CheckovRunner {
    $venvPython = Join-Path $script:ProjectRoot ".venv\Scripts\python.exe"
    $venvScript = Join-Path $script:ProjectRoot ".venv\Scripts\checkov"
    if ((Test-Path $venvPython) -and (Test-Path $venvScript)) {
        return @{ Python = $venvPython; Script = $venvScript }
    }
    $globalCmd = Get-Command "checkov" -ErrorAction SilentlyContinue
    if ($globalCmd) {
        $globalPy = (Get-Command "python" -ErrorAction SilentlyContinue).Source
        $scriptSibling = Join-Path (Split-Path -Parent $globalCmd.Source) "checkov"
        if ($globalPy -and (Test-Path $scriptSibling)) {
            return @{ Python = $globalPy; Script = $scriptSibling }
        }
        return @{ Python = $null; Script = $globalCmd.Source }
    }
    return $null
}

function Invoke-Checkov {
    param(
        [Parameter(Mandatory = $true)][string[]]$Arguments,
        [string]$WorkingDirectory = $script:ProjectRoot
    )
    $runner = Resolve-CheckovRunner
    if (-not $runner) {
        throw "Checkov is not installed."
    }
    if ($runner.Python) {
        $fullArgs = @($runner.Script) + $Arguments
        Invoke-CheckedCommand -Executable $runner.Python -Arguments $fullArgs -WorkingDirectory $WorkingDirectory
    }
    else {
        Invoke-CheckedCommand -Executable $runner.Script -Arguments $Arguments -WorkingDirectory $WorkingDirectory
    }
}

function Confirm-Action {
    param(
        [Parameter(Mandatory = $true)][string]$PromptText,
        [string]$ExpectedInput = "yes"
    )
    $response = Read-Host "$PromptText (type '$ExpectedInput' to proceed)"
    if ($response -ne $ExpectedInput) {
        Write-Host "[CANCELLED] Confirmation did not match '$ExpectedInput'. Aborting safely." -ForegroundColor Yellow
        return $false
    }
    return $true
}
