param(
    [string]$OutputDirectory = "",

    [string]$PythonExecutable = "python",

    [string]$IndexUrl = "",

    [string[]]$ExtraIndexUrl = @(),

    [string[]]$IgnoreVuln = @(),

    [switch]$FailOnFindings,

    [switch]$CreateDispositionStub,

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
$requirementsPath = Join-Path $resolvedOutputDirectory "runtime-requirements.lock.txt"
$reportPath = Join-Path $resolvedOutputDirectory "pip-audit-report.json"
$metadataPath = Join-Path $resolvedOutputDirectory "pip-audit-metadata.json"

Invoke-UvCommand -ArgumentList @(
    "export",
    "--format", "requirements.txt",
    "--locked",
    "--no-header",
    "--no-dev",
    "--no-group", "release",
    "--output-file", $requirementsPath
) -FriendlyName "uv export runtime dependencies for pip-audit" | Out-Null

$argumentList = @(
    "-m", "pip_audit",
    "-r", $requirementsPath,
    "-f", "json",
    "-o", $reportPath
)

if ($IndexUrl) {
    $argumentList += @("--index-url", $IndexUrl)
}

foreach ($url in $ExtraIndexUrl) {
    $argumentList += @("--extra-index-url", $url)
}

foreach ($vulnId in $IgnoreVuln) {
    $argumentList += @("--ignore-vuln", $vulnId)
}

try {
    $auditResult = Invoke-CheckedCommand -FilePath $PythonExecutable -ArgumentList $argumentList -AllowedExitCodes @(0, 1) -FriendlyName "pip-audit"
}
catch {
    throw "pip-audit did not run successfully. Install it in the release environment with 'python -m pip install pip-audit'. $($_.Exception.Message)"
}

$metadata = [ordered]@{
    generated_utc          = (Get-Date).ToUniversalTime().ToString("o")
    script                 = "tools/release/run_dependency_audit.ps1"
    requirements_path      = $requirementsPath
    report_path            = $reportPath
    exit_code              = $auditResult.ExitCode
    findings_present       = [bool]($auditResult.ExitCode -eq 1)
    environment_info       = $environmentInfo
    ignored_vulnerabilities = $IgnoreVuln
}

Write-Utf8File -Path $metadataPath -Content ($metadata | ConvertTo-Json -Depth 5)

if ($CreateDispositionStub) {
    $templatePath = Join-Path $repoRoot "docs\release_templates\VULNERABILITY_DISPOSITION_TEMPLATE.md"
    $destinationPath = Join-Path $resolvedOutputDirectory "VULNERABILITY_DISPOSITION.md"
    Copy-TemplateFile -SourcePath $templatePath -DestinationPath $destinationPath
}

Write-Host "Dependency audit report written to:"
Write-Host "  $reportPath"

if ($auditResult.ExitCode -eq 1) {
    Write-Warning "pip-audit reported one or more known vulnerabilities. Review the report and complete a disposition record."
    if ($FailOnFindings) {
        throw "Known vulnerabilities were detected by pip-audit."
    }
}
