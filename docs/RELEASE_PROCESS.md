# Release Process and Support Lifecycle

This document defines the current packaging, release, and maintenance model for SAP Automation as of March 26, 2026.

Use [Application Security and Release Checklist](APPLICATION_SECURITY_AND_RELEASE_CHECKLIST.md) as the per-release signoff artifact. Use [Security Hardening Remediation Plan](SECURITY_HARDENING_REMEDIATION_PLAN.md) for hardening controls that are not yet fully implemented in the current release process. Use [Release Templates](release_templates/README.md) and [Release Governance](release_governance/README.md) to assemble the release evidence that closes the current manual-release controls.

Release dependency evidence should be generated from the repository's dedicated `uv` virtual environment, not from a developer's global Python installation.

## 1. Deployment Model

Expected client deployment:
- SAP GUI for Windows installed on the client machine
- packaged `SAP_Automation.exe` provided by the release owner
- optional `SAP_Automation_KeyringSmoke.exe` for environment validation

End users do not need:
- Python
- `pip`
- separate library installs
- Office macros

## 2. Release Outputs

Each packaged build produces:
- `dist\SAP_Automation.exe`
- `dist\SAP_Automation_KeyringSmoke.exe`
- `dist\SHA256SUMS.txt`
- `dist\installer\SAP_Automation-<version>-setup.exe` when Inno Setup is available

## 2.1 Locked Dependency Inputs

Dependency source files:
- `pyproject.toml` for runtime, development, and release-tooling dependency declarations

Locked input:
- `uv.lock` for the reviewed exact package set used by development and release workflows

Refresh the committed lock files with:

```powershell
uv lock
```

## 3. Build Workflow

Run the standard packaging script:

```powershell
powershell -ExecutionPolicy Bypass -File tools\build_release.ps1
```

The script:
1. removes stale `build\` and `dist\` output
2. builds the main executable from `SAP_Automation.spec`
3. builds the keyring smoke-test executable
4. runs the packaged keyring smoke test
5. writes SHA-256 checksums for the EXE files

## 3.1 Release Evidence Preparation

Before client distribution, create a release evidence bundle and populate the dependency evidence:

```powershell
uv sync --locked --no-dev --group release
powershell -ExecutionPolicy Bypass -File tools\release\new_release_evidence_bundle.ps1 -Version <version> -Tag <tag>
powershell -ExecutionPolicy Bypass -File tools\release\export_dependency_manifest.ps1 -PythonExecutable .venv\Scripts\python.exe -OutputDirectory reports\release_evidence\<bundle>\01_dependencies
powershell -ExecutionPolicy Bypass -File tools\release\run_dependency_audit.ps1 -PythonExecutable .venv\Scripts\python.exe -OutputDirectory reports\release_evidence\<bundle>\01_dependencies -CreateDispositionStub
```

When SBOM generation is in scope for the release, also run:

```powershell
powershell -ExecutionPolicy Bypass -File tools\release\generate_sbom.ps1 -PythonExecutable .venv\Scripts\python.exe -OutputDirectory reports\release_evidence\<bundle>\01_dependencies
```

The bundle contents and required evidence are defined in [Release Evidence Bundle Spec](release_governance/RELEASE_EVIDENCE_BUNDLE_SPEC.md).

## 4. Smoke Test

The smoke test is implemented in `tools\keyring_smoke_test.py`.

What it verifies:
- a usable keyring backend is available
- password write succeeds
- password read succeeds
- password delete succeeds

Required successful output:

```text
result=ok
```

## 5. Release Validation Checklist

Before distributing a client build:
- confirm the packaged keyring smoke test returns `result=ok`
- confirm `%LOCALAPPDATA%\SAP Automation\` is being used for config, exports, logs, and temp storage
- confirm no passwords are written to JSON files, history, or debug logs
- confirm Windows Event Log auditing works when enabled
- confirm supported transactions `SM50`, `SM51`, and `ST06` run correctly in the target environment
- confirm the packaged EXE starts without Python installed on the target machine
- complete the release validation worksheet, transaction validation matrix, and failure-mode worksheet inside the release evidence bundle

## 6. Code Signing

The repository contains manual signing support in `tools\release\sign_release_artifacts.ps1`.

Supported signing paths:
1. a runner-local Authenticode certificate in the Windows certificate store
2. an explicitly supplied certificate thumbprint
3. an explicitly supplied PFX path and password environment variable

The signing script can use a local technical certificate for dry-run validation, but client-facing releases should still use an approved organizational code-signing certificate or signing service, and the signing record must be archived in the release evidence bundle.

## 7. Support Lifecycle

Current maintenance approach:
- central packaged releases rather than endpoint package management
- quarterly runtime dependency review
- out-of-cycle rebuilds for critical or actively exploited vulnerabilities
- per-release packaging and smoke-test validation
- per-release evidence bundle with dependency review, validation, signing, and client handoff records

This repository does not currently implement:
- automatic self-update
- endpoint patch orchestration
- unattended signing with an enterprise-approved external signing service

## 8. GitHub Actions

The repository now contains GitHub automation under `.github/workflows/`:
- `ci.yml` verifies the lockfile, runs Ruff, and runs pytest on Windows
- `release.yml` builds tagged Windows releases from `uv.lock`, generates dependency evidence, generates an SBOM, packages the installer, stages release assets, and publishes a GitHub Release

Current hosted-runner prerequisites:
- GitHub-hosted Windows runner
- Python from `.python-version`
- `uv` installed by `astral-sh/setup-uv`
- Inno Setup installed on the runner, or `INNO_SETUP_COMPILER` pointing to `ISCC.exe`

Advanced signing remains outside the default GitHub workflow and should be added only when trusted signing material and approval boundaries are ready.

## 8. Runtime Dependency Set

Current maintained runtime dependencies are declared in `pyproject.toml` and locked in `uv.lock`.

## 9. Source-Based Development Notes

For developers only:
- install dependencies with `uv sync --locked --group dev`
- run from source with `uv run python src\gui\app.py`

`run_gui.bat` exists as a developer convenience script, but it is not the recommended client deployment mechanism.
