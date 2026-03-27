param(
    [Parameter(Mandatory = $true)]
    [string]$Version,

    [string]$DistDirectory = "",

    [string]$OutputDirectory = "",

    [string]$InnoSetupCompiler = "",

    [string]$OutputBaseFilename = ""
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

. "$PSScriptRoot\Common.ps1"

$repoRoot = Get-ReleaseRepoRoot -ScriptRoot $PSScriptRoot

if (-not $DistDirectory) {
    $DistDirectory = Join-Path $repoRoot "dist"
}

if (-not $OutputDirectory) {
    $OutputDirectory = Join-Path $DistDirectory "installer"
}

if (-not $OutputBaseFilename) {
    $OutputBaseFilename = "SAP_Automation-$Version-setup"
}

if (-not $InnoSetupCompiler) {
    $candidatePaths = @()
    if ($env:INNO_SETUP_COMPILER) {
        $candidatePaths += $env:INNO_SETUP_COMPILER
    }

    $candidatePaths += @(
        "C:\Program Files (x86)\Inno Setup 6\ISCC.exe",
        "C:\Program Files\Inno Setup 6\ISCC.exe",
        (Join-Path $env:LOCALAPPDATA "Programs\Inno\ISCC.exe"),
        (Join-Path $env:LOCALAPPDATA "Programs\Inno Setup 6\ISCC.exe"),
        (Join-Path $repoRoot ".local-tools\inno-setup\ISCC.exe")
    )

    $InnoSetupCompiler = $candidatePaths | Where-Object {
        -not [string]::IsNullOrWhiteSpace($_) -and (Test-Path -LiteralPath $_)
    } | Select-Object -First 1
}

if (-not $InnoSetupCompiler -or -not (Test-Path -LiteralPath $InnoSetupCompiler)) {
    throw "Inno Setup compiler not found. Set -InnoSetupCompiler or INNO_SETUP_COMPILER to ISCC.exe."
}

$requiredArtifacts = @(
    (Join-Path $DistDirectory "SAP_Automation.exe"),
    (Join-Path $DistDirectory "SAP_Automation_KeyringSmoke.exe"),
    (Join-Path $DistDirectory "SHA256SUMS.txt")
)

foreach ($artifact in $requiredArtifacts) {
    if (-not (Test-Path -LiteralPath $artifact)) {
        throw "Required build artifact missing: $artifact"
    }
}

Ensure-Directory -Path $OutputDirectory | Out-Null

$installerSpec = Join-Path $repoRoot "installer\SAP_Automation.iss"
$arguments = @(
    "/Qp",
    "/DAppVersion=$Version",
    "/DSourceDir=$DistDirectory",
    "/DOutputDir=$OutputDirectory",
    "/DOutputBaseFilename=$OutputBaseFilename",
    $installerSpec
)

Invoke-CheckedCommand -FilePath $InnoSetupCompiler -ArgumentList $arguments -FriendlyName "build installer" | Out-Null

$installerPath = Join-Path $OutputDirectory "$OutputBaseFilename.exe"
if (-not (Test-Path -LiteralPath $installerPath)) {
    throw "Expected installer not found after build: $installerPath"
}

Write-Host "Installer built:"
Write-Host "  $installerPath"
