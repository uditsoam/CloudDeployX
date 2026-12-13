<#
.SYNOPSIS
    Runs automated HTTPS, redirect, asset, metadata, and private-S3 checks.
#>
[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)]
    [ValidateSet("dev", "staging", "prod")]
    [string]$Environment,

    [string]$Region = "ap-south-1",
    [int]$Retries = 0
)

. "$PSScriptRoot\common.ps1"

Write-Banner -Title "CloudDeployX :: Health Check ($($Environment.ToUpper()))"

Assert-CommandExists -Name "python" | Out-Null
Assert-CommandExists -Name "terraform" | Out-Null

$argsList = @(
    "automation\health_check.py",
    "--env", $Environment,
    "--region", $Region
)

if ($Retries -gt 0) {
    $argsList += @("--retries", "$Retries")
}

Invoke-CheckedCommand -Executable "python" -Arguments $argsList
