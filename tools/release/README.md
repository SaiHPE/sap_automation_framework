# Release Tooling

These scripts prepare the manual release evidence required by the current hardening plan.

## Scripts

| Script | Purpose |
|--------|---------|
| `new_release_evidence_bundle.ps1` | create the standard release-evidence folder structure and seed it with templates |
| `export_dependency_manifest.ps1` | capture `pyproject.toml`, `uv.lock`, exported dependency snapshots, `pip freeze --all`, and `pip list --format json` output |
| `run_dependency_audit.ps1` | run `pip-audit` and save the report plus scan metadata |
| `generate_sbom.ps1` | generate a CycloneDX JSON SBOM from the current dependency input |
| `build_installer.ps1` | package the built executables and checksum file into an Inno Setup installer |
| `sign_release_artifacts.ps1` | sign release binaries or installers with SignTool or PowerShell Authenticode and verify the resulting signatures |
| `write_checksums.ps1` | generate or regenerate `SHA256SUMS.txt` for packaged release artifacts |
| `stage_release_assets.ps1` | assemble binaries, installer output, and evidence into one staged release directory |

## Typical Manual Flow

1. Refresh the committed `uv.lock` file when dependencies change.
2. Sync the repository `.venv` from the locked release input.
3. Create the release evidence bundle.
4. Export the dependency manifest.
5. Run the vulnerability scan and SBOM generation against the locked runtime input.
6. Run `tools\build_release.ps1`.
7. Run `build_installer.ps1`.
8. Complete signing, regenerate checksums, and stage the final release assets.
9. Publish the staged assets through GitHub Releases for a tagged release.
10. Fill out the validation and handoff templates in the bundle.

The dependency evidence scripts are intended to run only from an isolated virtual environment. They will refuse to run against a global interpreter unless `-AllowNonIsolatedPython` is passed intentionally for a non-release dry run.

## Example

```powershell
uv lock
uv sync --locked --no-dev --group release
powershell -ExecutionPolicy Bypass -File tools\release\new_release_evidence_bundle.ps1 -Version 1.0.0 -Tag v1.0.0
powershell -ExecutionPolicy Bypass -File tools\release\export_dependency_manifest.ps1 -PythonExecutable .venv\Scripts\python.exe -OutputDirectory reports\release_evidence\v1.0.0\01_dependencies
powershell -ExecutionPolicy Bypass -File tools\release\run_dependency_audit.ps1 -PythonExecutable .venv\Scripts\python.exe -OutputDirectory reports\release_evidence\v1.0.0\01_dependencies
powershell -ExecutionPolicy Bypass -File tools\release\generate_sbom.ps1 -PythonExecutable .venv\Scripts\python.exe -OutputDirectory reports\release_evidence\v1.0.0\01_dependencies
powershell -ExecutionPolicy Bypass -File tools\build_release.ps1 -PythonExecutable .venv\Scripts\python.exe
powershell -ExecutionPolicy Bypass -File tools\release\build_installer.ps1 -Version 1.0.0
```

The release automation in `.github/workflows/release.yml` runs the same `uv` and PowerShell flow on GitHub-hosted Windows runners. Advanced signing remains intentionally manual until trusted signing material is ready to be added.
