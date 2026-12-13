<#
.SYNOPSIS
    Lists release history or rolls back an environment to a previous stable release.
#>
[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)]
    [ValidateSet("dev", "staging", "prod")]
    [string]$Environment,

    [string]$TargetRelease = "",
    [string]$Profile = "clouddeployx",
    [string]$Region = "ap-south-1",
    [switch]$List
)

. "$PSScriptRoot\common.ps1"

Write-Banner -Title "CloudDeployX :: Rollback Controller ($($Environment.ToUpper()))"

Assert-CommandExists -Name "python" | Out-Null
Assert-AwsAuthenticated -Profile $Profile | Out-Null

$argsList = @(
    "automation\rollback.py",
    "--env", $Environment,
    "--profile", $Profile,
    "--region", $Region
)

if ($List) {
    $argsList += "--list"
}
else {
    if ($Environment -eq "prod") {
        $approved = Confirm-Action -PromptText "Confirm PRODUCTION rollback?" -ExpectedInput "ROLLBACK PROD"
        if (-not $approved) {
            exit 1
        }
    }
    if ($TargetRelease -ne "") {
        $argsList += @("--target-release", $TargetRelease)
    }
}

Invoke-CheckedCommand -Executable "python" -Arguments $argsList
