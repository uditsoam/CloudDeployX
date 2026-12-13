<#
.SYNOPSIS
    Validates prerequisites, local website tests, and optionally checks AWS identity.
#>
[CmdletBinding()]
param(
    [string]$Profile = "clouddeployx",
    [switch]$SkipAwsCheck
)

. "$PSScriptRoot\common.ps1"

Write-Banner -Title "CloudDeployX :: Local Environment & Prerequisite Check"

$tools = @(
    @{ Name = "aws";       Required = $true;  Args = @("--version") },
    @{ Name = "terraform"; Required = $true;  Args = @("version") },
    @{ Name = "git";       Required = $true;  Args = @("--version") },
    @{ Name = "python";    Required = $true;  Args = @("--version") },
    @{ Name = "gh";        Required = $false; Args = @("--version") }
)

foreach ($tool in $tools) {
    $found = Get-Command $tool.Name -ErrorAction SilentlyContinue
    if ($found) {
        $ver = & $tool.Name @($tool.Args) 2>&1 | Select-Object -First 1
        Write-Host ("[OK]   {0,-10} -> {1}" -f $tool.Name, $ver) -ForegroundColor Green
    }
    elseif ($tool.Required) {
        throw "Required tool '$($tool.Name)' is missing. Install it before continuing (see COMMANDS.md)."
    }
    else {
        Write-Host ("[WARN] {0,-10} -> NOT FOUND (optional for local deploy; needed for GitHub CLI step)" -f $tool.Name) -ForegroundColor Yellow
    }
}

$checkovRunner = Resolve-CheckovRunner
if ($checkovRunner) {
    if ($checkovRunner.Python) {
        $ckvVer = & $checkovRunner.Python $checkovRunner.Script --version 2>$null | Select-Object -First 1
        Write-Host ("[OK]   {0,-10} -> {1} ({2})" -f "checkov", $ckvVer, $checkovRunner.Script) -ForegroundColor Green
    }
    else {
        $ckvVer = & $checkovRunner.Script --version 2>$null | Select-Object -First 1
        Write-Host ("[OK]   {0,-10} -> {1} ({2})" -f "checkov", $ckvVer, $checkovRunner.Script) -ForegroundColor Green
    }
}
else {
    Write-Host "[WARN] checkov    -> NOT FOUND (install inside .venv via COMMANDS.md Step 2)" -ForegroundColor Yellow
}

Write-Host "`n[TEST] Running local Python unit & website validation tests..." -ForegroundColor Yellow
Invoke-CheckedCommand -Executable "python" -Arguments @("-m", "unittest", "discover", "-s", "tests", "-v")

if (-not $SkipAwsCheck) {
    Write-Host ""
    try {
        Assert-AwsAuthenticated -Profile $Profile | Out-Null
    }
    catch {
        Write-Host "[WARN] $($_.Exception.Message)" -ForegroundColor Yellow
        Write-Host "       Local validation passed. Configure AWS profile '$Profile' before running bootstrap.ps1." -ForegroundColor Yellow
    }
}

Write-Host "`n[DONE] Setup check completed." -ForegroundColor Green
