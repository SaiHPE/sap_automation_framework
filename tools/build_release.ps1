param(
    [string]$PythonExecutable = ""
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

$repoRoot = Split-Path -Parent $PSScriptRoot
Set-Location $repoRoot
$defaultProjectPython = Join-Path $repoRoot ".venv\Scripts\python.exe"
if (-not $PythonExecutable) {
    if (Test-Path -LiteralPath $defaultProjectPython) {
        $PythonExecutable = $defaultProjectPython
    }
    else {
        $PythonExecutable = "python"
    }
}
$pyInstallerBuildRoot = Join-Path $repoRoot "build\pyinstaller"
$distRoot = Join-Path $repoRoot "dist"

Write-Host "Cleaning previous build artifacts..."
Remove-Item $pyInstallerBuildRoot -Recurse -Force -ErrorAction SilentlyContinue
Remove-Item $distRoot -Recurse -Force -ErrorAction SilentlyContinue

Write-Host "Building SAP Automation GUI package..."
& $PythonExecutable -m PyInstaller SAP_Automation.spec --noconfirm --workpath $pyInstallerBuildRoot --distpath $distRoot
if ($LASTEXITCODE -ne 0) {
    throw "PyInstaller failed while building SAP_Automation.exe."
}

Write-Host "Verifying packaged Flet assets..."
$archiveListing = & $PythonExecutable -m PyInstaller.utils.cliutils.archive_viewer "$distRoot\SAP_Automation.exe" -l 2>&1 | Out-String
if ($archiveListing -notmatch "flet[\\/]+controls[\\/]+material[\\/]+icons\.json") {
    throw "Packaged SAP_Automation.exe is missing flet/controls/material/icons.json."
}
if ($archiveListing -notmatch "flet_desktop[\\/]+app[\\/]+flet[\\/]+flet\.exe") {
    throw "Packaged SAP_Automation.exe is missing the Flet desktop runtime."
}

Write-Host "Building keyring smoke-test package..."
& $PythonExecutable -m PyInstaller tools\keyring_smoke_test.py --name SAP_Automation_KeyringSmoke --onefile --console --noconfirm --workpath $pyInstallerBuildRoot --distpath $distRoot --specpath $pyInstallerBuildRoot
if ($LASTEXITCODE -ne 0) {
    throw "PyInstaller failed while building SAP_Automation_KeyringSmoke.exe."
}

Write-Host "Running packaged keyring smoke test..."
& "$distRoot\SAP_Automation_KeyringSmoke.exe"
if ($LASTEXITCODE -ne 0) {
    throw "Packaged keyring smoke test failed."
}

Write-Host "Generating SHA-256 checksums..."
$checksumPath = Join-Path $distRoot "SHA256SUMS.txt"
Get-ChildItem $distRoot -Filter *.exe | ForEach-Object {
    $hash = Get-FileHash $_.FullName -Algorithm SHA256
    "{0} *{1}" -f $hash.Hash, $_.Name
} | Set-Content -Path $checksumPath -Encoding ascii

Write-Host ""
Write-Host "Release build complete."
Write-Host "Artifacts:"
Get-ChildItem $distRoot | Select-Object Name, Length, LastWriteTime
Write-Host ""
Write-Host "Next step: sign the EXE files before client distribution."
