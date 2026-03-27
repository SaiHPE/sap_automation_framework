param(
    [string]$OutputDirectory = "",

    [string]$PythonExecutable = "python",

    [string]$IndexUrl = "",

    [string[]]$ExtraIndexUrl = @(),

    [switch]$AllowNonIsolatedPython
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

. "$PSScriptRoot\Common.ps1"

$repoRoot = Get-ReleaseRepoRoot -ScriptRoot $PSScriptRoot

if (-not $OutputDirectory) {
    $OutputDirectory = Join-Path $repoRoot "reports\release_evidence\scratch\01_dependencies"
}

$resolvedOutputDirectory = Ensure-Directory -Path $OutputDirectory
$environmentInfo = Assert-IsolatedPythonEnvironment -PythonExecutable $PythonExecutable -AllowNonIsolatedPython:$AllowNonIsolatedPython
$sbomPath = Join-Path $resolvedOutputDirectory "sbom.cyclonedx.json"
$metadataPath = Join-Path $resolvedOutputDirectory "sbom-generation-metadata.json"

Invoke-UvCommand -ArgumentList @(
    "export",
    "--format", "cyclonedx1.5",
    "--locked",
    "--no-dev",
    "--no-group", "release",
    "--output-file", $sbomPath
) -FriendlyName "uv export CycloneDX SBOM" | Out-Null

$metadata = [ordered]@{
    generated_utc     = (Get-Date).ToUniversalTime().ToString("o")
    script            = "tools/release/generate_sbom.ps1"
    uv_lock_path      = (Join-Path $repoRoot "uv.lock")
    sbom_path         = $sbomPath
    environment_info  = $environmentInfo
}

Write-Utf8File -Path $metadataPath -Content ($metadata | ConvertTo-Json -Depth 5)

Write-Host "SBOM written to:"
Write-Host "  $sbomPath"
