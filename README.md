# SAP Automation

SAP Automation is a Windows desktop application for running a small set of SAP GUI monitoring transactions, capturing local outputs, and keeping an auditable local operating model.

This repository reflects the current application state as of March 24, 2026.

## Current Scope

The current shipped scope is intentionally narrow:
- SAP GUI connection management using SAP Logon entries
- Authentication modes: `manual`, `stored_credential`, and `sso`
- Supported transactions: `SM50` and `SM51`
- Local exports: Excel, screenshots, and optional PDF reports
- Batch creation and scheduled batch execution
- Local retention cleanup for exports, history, and debug logs
- Windows Event Log audit events for key application actions

Not in scope for the current version:
- SMTP/email notifications
- Office macros or Excel VBA
- Transactions beyond `SM50` and `SM51`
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
pip install -r requirements.txt
```

Run from source:

```powershell
python src\gui\app.py
```

Run the keyring smoke test:

```powershell
python tools\keyring_smoke_test.py
```

## Packaging

Build the packaged artifacts:

```powershell
powershell -ExecutionPolicy Bypass -File tools\build_release.ps1
```

That build script:
- removes stale `build\` and `dist\` output
- builds `dist\SAP_Automation.exe`
- builds `dist\SAP_Automation_KeyringSmoke.exe`
- runs the packaged keyring smoke test
- writes `dist\SHA256SUMS.txt`

Code signing remains a release-owner step outside this repository.

## Documentation

Current source-of-truth documentation lives in [docs/README.md](docs/README.md).

Recommended reading order:
1. [docs/CURRENT_STATE_AND_LIMITATIONS.md](docs/CURRENT_STATE_AND_LIMITATIONS.md)
2. [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)
3. [docs/SECURITY_AND_DATA_HANDLING.md](docs/SECURITY_AND_DATA_HANDLING.md)
4. [docs/RELEASE_PROCESS.md](docs/RELEASE_PROCESS.md)
