param(
    [string]$OutputDirectory = "",

    [string]$PythonExecutable = "python",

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
$pyprojectPath = Join-Path $repoRoot "pyproject.toml"
$lockPath = Join-Path $repoRoot "uv.lock"
$runtimeExportPath = Join-Path $resolvedOutputDirectory "runtime-requirements.lock.txt"
$releaseExportPath = Join-Path $resolvedOutputDirectory "release-tooling-requirements.lock.txt"

$pipVersionResult = Invoke-CheckedCommand -FilePath $PythonExecutable -ArgumentList @("-m", "pip", "--version") -FriendlyName "pip version check"
$freezeResult = Invoke-CheckedCommand -FilePath $PythonExecutable -ArgumentList @("-m", "pip", "freeze", "--all") -FriendlyName "pip freeze"
$listResult = Invoke-CheckedCommand -FilePath $PythonExecutable -ArgumentList @("-m", "pip", "list", "--format", "json") -FriendlyName "pip list"

$pyprojectSnapshotPath = Join-Path $resolvedOutputDirectory "pyproject.toml.snapshot.txt"
$lockSnapshotPath = Join-Path $resolvedOutputDirectory "uv.lock.snapshot.txt"
$freezePath = Join-Path $resolvedOutputDirectory "pip-freeze-all.txt"
$listPath = Join-Path $resolvedOutputDirectory "pip-list.json"
$metadataPath = Join-Path $resolvedOutputDirectory "dependency-manifest-metadata.json"

Write-Utf8File -Path $pyprojectSnapshotPath -Content (Get-Content -Path $pyprojectPath)
Write-Utf8File -Path $lockSnapshotPath -Content (Get-Content -Path $lockPath)
Write-Utf8File -Path $freezePath -Content $freezeResult.Output
Write-Utf8File -Path $listPath -Content $listResult.Output

Invoke-UvCommand -ArgumentList @(
    "export",
    "--format", "requirements.txt",
    "--locked",
    "--no-header",
    "--no-dev",
    "--no-group", "release",
    "--output-file", $runtimeExportPath
) -FriendlyName "uv export runtime dependencies" | Out-Null

Invoke-UvCommand -ArgumentList @(
    "export",
    "--format", "requirements.txt",
    "--locked",
    "--no-header",
    "--no-dev",
    "--only-group", "release",
    "--output-file", $releaseExportPath
) -FriendlyName "uv export release tooling dependencies" | Out-Null

$metadata = [ordered]@{
    generated_utc     = (Get-Date).ToUniversalTime().ToString("o")
    script            = "tools/release/export_dependency_manifest.ps1"
    python_executable = $PythonExecutable
    pip_version       = ($pipVersionResult.Output | Out-String).Trim()
    pyproject_path    = $pyprojectPath
    uv_lock_path      = $lockPath
    output_directory  = $resolvedOutputDirectory
    environment_info  = $environmentInfo
    generated_files   = @(
        "pyproject.toml.snapshot.txt",
        "uv.lock.snapshot.txt",
        "runtime-requirements.lock.txt",
        "release-tooling-requirements.lock.txt",
        "pip-freeze-all.txt",
        "pip-list.json"
    )
}

Write-Utf8File -Path $metadataPath -Content ($metadata | ConvertTo-Json -Depth 5)

Write-Host "Dependency manifest files written to:"
Write-Host "  $resolvedOutputDirectory"
