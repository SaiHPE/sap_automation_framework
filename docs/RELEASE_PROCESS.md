# Release Process and Support Lifecycle

This document defines the current packaging, release, and maintenance model for SAP Automation as of March 24, 2026.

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
- confirm supported transactions `SM50` and `SM51` run correctly in the target environment
- confirm the packaged EXE starts without Python installed on the target machine

## 6. Code Signing

Code signing is required before client distribution, but it is not automated by this repository.

Release owners should:
1. sign `dist\SAP_Automation.exe`
2. sign `dist\SAP_Automation_KeyringSmoke.exe` if it will be shared externally
3. regenerate checksums after signing if the binaries change

## 7. Support Lifecycle

Current maintenance approach:
- central packaged releases rather than endpoint package management
- quarterly runtime dependency review
- out-of-cycle rebuilds for critical or actively exploited vulnerabilities
- per-release packaging and smoke-test validation

This repository does not currently implement:
- automatic self-update
- endpoint patch orchestration
- automatic code signing

## 8. Runtime Dependency Set

Current maintained runtime dependencies:
- `flet`
- `pywin32`
- `pandas`
- `openpyxl`
- `reportlab`
- `keyring`
- `Pillow`
- `apscheduler`

## 9. Source-Based Development Notes

For developers only:
- install dependencies with `pip install -r requirements.txt`
- run from source with `python src\gui\app.py`

`run_gui.bat` exists as a developer convenience script, but it is not the recommended client deployment mechanism.
