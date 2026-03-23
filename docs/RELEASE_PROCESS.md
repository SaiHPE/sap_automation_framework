# Release Process

This document defines the release process for packaged SAP Automation builds.

## Release Outputs

Each release build produces:
- `dist\SAP_Automation.exe`
- `dist\SAP_Automation_KeyringSmoke.exe`
- `dist\SHA256SUMS.txt`

## Build Workflow

Run the standard release script:

```powershell
powershell -ExecutionPolicy Bypass -File tools\build_release.ps1
```

The script performs these steps:
1. Removes stale `build/` and `dist/` output.
2. Builds the main desktop executable from `SAP_Automation.spec`.
3. Builds the one-file keyring smoke-test executable.
4. Executes the packaged keyring smoke test to confirm the bundled EXE still resolves the Windows Credential Manager backend.
5. Generates SHA-256 checksums for packaged executables.

## Release Checks

Before distributing a build:
- Verify the packaged keyring smoke test returns `result=ok`.
- Confirm SAP GUI is the only external runtime prerequisite.
- Confirm `%LOCALAPPDATA%\SAP Automation\` is used for config, exports, and logs.
- Confirm no passwords appear in JSON files, logs, or history records.
- Confirm Windows Event Log auditing is enabled unless the client explicitly accepts a reduced posture.

## Code Signing

Code signing is required before client distribution, but it is environment-specific and is not automated by the repository.

Release owners should:
1. Sign `dist\SAP_Automation.exe`.
2. Sign `dist\SAP_Automation_KeyringSmoke.exe` if it will be shared outside the build team.
3. Recompute and redistribute checksums if signing changes the binaries.

## Maintenance Cadence

- Review runtime dependencies at least quarterly.
- Rebuild out of cycle for critical or actively exploited vulnerabilities.
- Re-run the packaged smoke test on the target packaging environment before each client release.
