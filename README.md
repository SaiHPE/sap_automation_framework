# SAP Automation

SAP Automation is a Windows desktop application for running a small set of SAP GUI monitoring transactions, capturing managed local outputs, and keeping an auditable local operating model.

This repository reflects the current application state as of March 27, 2026.

## Current Scope

The current shipped scope is intentionally narrow:
- SAP GUI connection management using SAP Logon entries
- Profile-based authentication strategies: `existing_session`, `prompt_password`, and `stored_password`
- Supported transactions: `SM50`, `SM51`, `ST06`, and `DB02`
- Local outputs: Excel, screenshots, and optional PDF reports
- Batch creation, scheduling, and manual execution
- Retention cleanup for exports, history, and debug logs
- Windows Event Log audit events for key application actions

Not in scope for the current version:
- SMTP or email notifications
- Office macros or Excel VBA
- Transactions beyond `SM50`, `SM51`, `ST06`, and `DB02`
- Non-Windows deployment

## Storage and Security Model

Non-secret application data is stored under:

```text
%LOCALAPPDATA%\SAP Automation\
```

Key folders:
- `%LOCALAPPDATA%\SAP Automation\config\`
- `%LOCALAPPDATA%\SAP Automation\exports\`
- `%LOCALAPPDATA%\SAP Automation\logs\`
- `%LOCALAPPDATA%\SAP Automation\temp\`

SAP passwords are not stored in JSON files, debug logs, or generated reports. Stored credentials use Windows Credential Manager through `keyring`.

## Prerequisites

- Windows 10 or Windows 11
- SAP GUI for Windows with scripting enabled
- Python 3.10+ only for source-based development

For client deployment, the expected model is a packaged and signed `SAP_Automation.exe` plus SAP GUI.

## Development

Install dependencies:

```powershell
uv sync --locked --group dev
```

Refresh the committed lock file when dependency inputs change:

```powershell
uv lock
```

Run from source:

```powershell
uv run python -m src.presentation.flet
```

Run the keyring smoke test:

```powershell
uv run python tools\keyring_smoke_test.py
```

Install local commit hooks:

```powershell
uv run pre-commit install
```

Quality commands:

```powershell
uv run ruff format --check .
uv run ruff check .
uv run mypy src tests
uv run pytest
uv run pre-commit run --all-files
```

## Packaging

Build the packaged executables:

```powershell
uv sync --locked --no-dev --group release
powershell -ExecutionPolicy Bypass -File tools\build_release.ps1 -PythonExecutable .venv\Scripts\python.exe
```

That build script:
- removes stale `build\` and `dist\` output
- builds `dist\SAP_Automation.exe`
- builds `dist\SAP_Automation_KeyringSmoke.exe`
- runs the packaged keyring smoke test
- writes `dist\SHA256SUMS.txt`

GitHub automation lives under `.github/workflows/`:
- `ci.yml` for lock verification, Ruff, mypy, and pytest
- `release.yml` for tagged Windows release builds, dependency evidence, SBOM generation, executable staging, and GitHub Release publication

Manual release-evidence tooling lives under `tools\release\`. The current release-control docs and templates live under `docs\release_governance\` and `docs\release_templates\`. Advanced signing remains a separate operational step and is intentionally not part of the default GitHub release workflow.

## Documentation

Current source-of-truth documentation lives in [docs/README.md](docs/README.md).

Recommended reading order:
1. [docs/CURRENT_STATE_AND_LIMITATIONS.md](docs/CURRENT_STATE_AND_LIMITATIONS.md)
2. [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)
3. [docs/SECURITY_AND_DATA_HANDLING.md](docs/SECURITY_AND_DATA_HANDLING.md)
4. [docs/APPLICATION_SECURITY_AND_RELEASE_CHECKLIST.md](docs/APPLICATION_SECURITY_AND_RELEASE_CHECKLIST.md)
5. [docs/SECURITY_HARDENING_REMEDIATION_PLAN.md](docs/SECURITY_HARDENING_REMEDIATION_PLAN.md)
6. [docs/release_templates/README.md](docs/release_templates/README.md)
7. [docs/release_governance/README.md](docs/release_governance/README.md)
8. [docs/RELEASE_PROCESS.md](docs/RELEASE_PROCESS.md)
