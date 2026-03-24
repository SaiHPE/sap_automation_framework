Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

$repoRoot = Split-Path -Parent $PSScriptRoot
Set-Location $repoRoot

Write-Host "Cleaning previous build artifacts..."
Remove-Item build -Recurse -Force -ErrorAction SilentlyContinue
Remove-Item dist -Recurse -Force -ErrorAction SilentlyContinue
Remove-Item SAP_Automation_KeyringSmoke.spec -Force -ErrorAction SilentlyContinue

Write-Host "Building SAP Automation GUI package..."
python -m PyInstaller SAP_Automation.spec --noconfirm

Write-Host "Building keyring smoke-test package..."
python -m PyInstaller tools\keyring_smoke_test.py --name SAP_Automation_KeyringSmoke --onefile --console --noconfirm

Write-Host "Running packaged keyring smoke test..."
& "$repoRoot\dist\SAP_Automation_KeyringSmoke.exe"
if ($LASTEXITCODE -ne 0) {
    throw "Packaged keyring smoke test failed."
}

Write-Host "Generating SHA-256 checksums..."
$checksumPath = Join-Path $repoRoot "dist\SHA256SUMS.txt"
Get-ChildItem "$repoRoot\dist" -Filter *.exe | ForEach-Object {
    $hash = Get-FileHash $_.FullName -Algorithm SHA256
    "{0} *{1}" -f $hash.Hash, $_.Name
} | Set-Content -Path $checksumPath -Encoding ascii

Write-Host ""
Write-Host "Release build complete."
Write-Host "Artifacts:"
Get-ChildItem "$repoRoot\dist" | Select-Object Name, Length, LastWriteTime
Write-Host ""
Write-Host "Next step: sign the EXE files before client distribution."
