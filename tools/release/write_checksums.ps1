param(
    [string]$InputDirectory = "",

    [string]$OutputPath = "",

    [string[]]$Patterns = @("*.exe", "*.msi"),

    [switch]$Recurse
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

. "$PSScriptRoot\Common.ps1"

$repoRoot = Get-ReleaseRepoRoot -ScriptRoot $PSScriptRoot

if (-not $InputDirectory) {
    $InputDirectory = Join-Path $repoRoot "dist"
}

if (-not $OutputPath) {
    $OutputPath = Join-Path $InputDirectory "SHA256SUMS.txt"
}

$files = foreach ($pattern in $Patterns) {
    Get-ChildItem -Path $InputDirectory -Filter $pattern -File -ErrorAction SilentlyContinue -Recurse:$Recurse
}

$hashLines = $files | Sort-Object Name | ForEach-Object {
    $hash = Get-FileHash $_.FullName -Algorithm SHA256
    $relativePath = $_.FullName.Substring($InputDirectory.Length).TrimStart('\')
    "{0} *{1}" -f $hash.Hash, $relativePath
}

Set-Content -Path $OutputPath -Value $hashLines -Encoding ascii

Write-Host "Checksum file written:"
Write-Host "  $OutputPath"
