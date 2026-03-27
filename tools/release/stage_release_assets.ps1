param(
    [Parameter(Mandatory = $true)]
    [string]$ReleaseVersion,

    [string]$DistDirectory = "",

    [string]$BundlePath = "",

    [string]$OutputRoot = ""
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

. "$PSScriptRoot\Common.ps1"

$repoRoot = Get-ReleaseRepoRoot -ScriptRoot $PSScriptRoot

if (-not $DistDirectory) {
    $DistDirectory = Join-Path $repoRoot "dist"
}

if (-not $OutputRoot) {
    $OutputRoot = Join-Path $repoRoot "out\release_assets"
}

$stageRoot = Ensure-Directory -Path (Join-Path $OutputRoot $ReleaseVersion)
$binariesDir = Ensure-Directory -Path (Join-Path $stageRoot "binaries")
$installerDir = Ensure-Directory -Path (Join-Path $stageRoot "installer")
$evidenceDir = Ensure-Directory -Path (Join-Path $stageRoot "evidence")

$binaryArtifacts = @(
    (Join-Path $DistDirectory "SAP_Automation.exe"),
    (Join-Path $DistDirectory "SAP_Automation_KeyringSmoke.exe"),
    (Join-Path $DistDirectory "SHA256SUMS.txt")
)

foreach ($artifact in $binaryArtifacts) {
    if (Test-Path -LiteralPath $artifact) {
        Copy-Item -LiteralPath $artifact -Destination $binariesDir -Force
    }
}

$installerSourceDir = Join-Path $DistDirectory "installer"
if (Test-Path -LiteralPath $installerSourceDir) {
    Get-ChildItem -Path $installerSourceDir -File | ForEach-Object {
        Copy-Item -LiteralPath $_.FullName -Destination $installerDir -Force
    }
}

if ($BundlePath -and (Test-Path -LiteralPath $BundlePath)) {
    Copy-Item -LiteralPath $BundlePath -Destination $evidenceDir -Recurse -Force
}

$manifestPath = Join-Path $stageRoot "release-assets-manifest.json"
$manifest = [ordered]@{
    release_version = $ReleaseVersion
    staged_utc = (Get-Date).ToUniversalTime().ToString("o")
    stage_root = $stageRoot
    files = @(
        Get-ChildItem -Path $stageRoot -Recurse -File | ForEach-Object {
            [ordered]@{
                relative_path = $_.FullName.Substring($stageRoot.Length + 1)
                size_bytes = $_.Length
                sha256 = (Get-FileHash $_.FullName -Algorithm SHA256).Hash
            }
        }
    )
}

Write-Utf8File -Path $manifestPath -Content ($manifest | ConvertTo-Json -Depth 6)

Write-Host "Release assets staged:"
Write-Host "  $stageRoot"
