# SAP Automation

SAP Automation is a Windows desktop application for SAP GUI transaction automation, scheduled batch execution, and managed export generation.

The current implementation is built around three operating rules:
- SAP login uses SAP-supported launch and attach flows.
- Secrets are stored only in Windows Credential Manager.
- Application data is stored under `%LOCALAPPDATA%\SAP Automation\` and audit events are written to Windows Event Log.

## Current Capabilities

- Connect to SAP by SAP Logon entry name
- Support `manual`, `stored_credential`, and `sso` authentication modes
- Run supported SAP transactions from the desktop UI
- Export Excel, PDF, and screenshots into a managed local exports folder
- Schedule batch runs
- Retain local files with configurable cleanup settings
- Emit structured audit events to Windows Event Log

## Managed Storage

The application stores non-secret local data under:

```text
%LOCALAPPDATA%\SAP Automation\
```

Key locations:
- `%LOCALAPPDATA%\SAP Automation\config\`
- `%LOCALAPPDATA%\SAP Automation\exports\`
- `%LOCALAPPDATA%\SAP Automation\logs\`
- `%LOCALAPPDATA%\SAP Automation\temp\`

SAP passwords are not written to JSON, logs, or report files. Stored credentials are kept in Windows Credential Manager through `keyring`.

## Prerequisites

- Windows 10 or Windows 11
- SAP GUI for Windows with scripting enabled
- Python 3.10+ for source-based development

For packaged end-user deployment, only SAP GUI and the signed `SAP_Automation.exe` are required.

## Development Setup

Install dependencies:

```powershell
pip install -r requirements.txt
```

Run the desktop app from source:

```powershell
python src\gui\app.py
```

Run the keyring smoke test:

```powershell
python tools\keyring_smoke_test.py
```

## Build and Release

Create a clean packaged build, run the bundled keyring smoke test, and generate SHA-256 checksums:

```powershell
powershell -ExecutionPolicy Bypass -File tools\build_release.ps1
```

The script:
- removes stale `build/` and `dist/` output
- builds `dist\SAP_Automation.exe`
- builds `dist\SAP_Automation_KeyringSmoke.exe`
- runs the packaged smoke test
- writes `dist\SHA256SUMS.txt`

Code signing remains an external release step and should be completed before client distribution.

## Documentation

Primary documentation lives in [docs/README.md](docs/README.md).

Use these as the current source of truth:
- [docs/SECURITY_AND_DATA_HANDLING.md](docs/SECURITY_AND_DATA_HANDLING.md)
- [docs/RELEASE_PROCESS.md](docs/RELEASE_PROCESS.md)

Older architecture and design documents are retained for background context only and are explicitly marked as historical where they still describe the pre-hardening model.
