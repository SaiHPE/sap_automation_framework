param(
    [Parameter(Mandatory = $true)]
    [string]$Version,

    [string]$Commit = "",

    [string]$Tag = "",

    [string]$BundleName = "",

    [string]$OutputRoot = "",

    [switch]$SkipTemplateCopies
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

. "$PSScriptRoot\Common.ps1"

$repoRoot = Get-ReleaseRepoRoot -ScriptRoot $PSScriptRoot

if (-not $OutputRoot) {
    $OutputRoot = Join-Path $repoRoot "reports\release_evidence"
}

$timestamp = Get-Date -Format "yyyyMMdd-HHmmss"

if (-not $BundleName) {
    if ($Tag) {
        $BundleName = "$Tag-$timestamp"
    }
    else {
        $BundleName = "v$Version-$timestamp"
    }
}

$bundleRoot = Ensure-Directory -Path (Join-Path $OutputRoot $BundleName)
$subdirectories = @(
    "00_release_record",
    "01_dependencies",
    "02_build_outputs",
    "03_validation",
    "04_signing",
    "05_handoff"
)

foreach ($relativePath in $subdirectories) {
    Ensure-Directory -Path (Join-Path $bundleRoot $relativePath) | Out-Null
}

$metadata = [ordered]@{
    version             = $Version
    commit              = $Commit
    tag                 = $Tag
    bundle_name         = $BundleName
    created_utc         = (Get-Date).ToUniversalTime().ToString("o")
    generated_by_script = "tools/release/new_release_evidence_bundle.ps1"
    bundle_root         = $bundleRoot
}

$bundleReadme = @"
# Release Evidence Bundle

This bundle was created for SAP Automation release version `$Version`.

## Standard Subfolders

- `00_release_record` for release notes and exceptions
- `01_dependencies` for dependency manifest, audit, and SBOM evidence
- `02_build_outputs` for build logs and checksum files
- `03_validation` for validation worksheets and evidence
- `04_signing` for signing approvals and verification output
- `05_handoff` for client handoff artifacts

See `docs/release_governance/RELEASE_EVIDENCE_BUNDLE_SPEC.md` in the repository for the full content requirements.
"@

Write-Utf8File -Path (Join-Path $bundleRoot "README.md") -Content $bundleReadme
Write-Utf8File -Path (Join-Path $bundleRoot "00_release_record\release-metadata.json") -Content ($metadata | ConvertTo-Json -Depth 5)

if (-not $SkipTemplateCopies) {
    $templateRoot = Join-Path $repoRoot "docs\release_templates"

    $templateMap = @{
        "RELEASE_NOTES_TEMPLATE.md"                  = "00_release_record\RELEASE_NOTES.md"
        "EXCEPTION_AND_RISK_ACCEPTANCE_TEMPLATE.md" = "00_release_record\EXCEPTION_AND_RISK_ACCEPTANCE.md"
        "DEPENDENCY_REVIEW_RECORD_TEMPLATE.md"      = "01_dependencies\DEPENDENCY_REVIEW_RECORD.md"
        "VULNERABILITY_DISPOSITION_TEMPLATE.md"     = "01_dependencies\VULNERABILITY_DISPOSITION.md"
        "RELEASE_VALIDATION_WORKSHEET.md"           = "03_validation\RELEASE_VALIDATION_WORKSHEET.md"
        "TRANSACTION_VALIDATION_MATRIX.md"          = "03_validation\TRANSACTION_VALIDATION_MATRIX.md"
        "FAILURE_MODE_VALIDATION_WORKSHEET.md"      = "03_validation\FAILURE_MODE_VALIDATION_WORKSHEET.md"
        "CLIENT_HANDOFF_CHECKLIST.md"               = "05_handoff\CLIENT_HANDOFF_CHECKLIST.md"
        "OPERATOR_GUIDE_TEMPLATE.md"                = "05_handoff\OPERATOR_GUIDE.md"
        "SUPPORT_RESPONSIBILITY_MATRIX_TEMPLATE.md" = "05_handoff\SUPPORT_RESPONSIBILITY_MATRIX.md"
    }

    foreach ($templateFile in $templateMap.Keys) {
        $sourcePath = Join-Path $templateRoot $templateFile
        $destinationPath = Join-Path $bundleRoot $templateMap[$templateFile]
        Copy-TemplateFile -SourcePath $sourcePath -DestinationPath $destinationPath
    }
}

Write-Host "Created release evidence bundle:"
Write-Host "  $bundleRoot"
