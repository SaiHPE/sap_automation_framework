# Security and Data Handling

## Summary

SAP Automation stores application metadata under `%LOCALAPPDATA%\SAP Automation\` and stores SAP secrets only in Windows Credential Manager through `keyring`. The application writes support logs locally and emits security-relevant audit events to Windows Event Log for central forwarding by the client environment.

## Client Answers

### Will log retention and storage satisfy IRAP requirements?

Yes, in the implemented target design, security-relevant audit events are written to Windows Event Log and can be retained centrally through the client's Windows Event Forwarding or SIEM controls for at least 18 months. Local debug logs are short-lived and rotated separately for support purposes.

Important note:
- Central retention still depends on the client's Windows logging and SIEM configuration.
- If central forwarding is not configured, the application can still run, but the organisation should not claim that IRAP-aligned retention is fully satisfied.

### How is the data stored, viewed, moved, and deleted?

Storage:
- SAP passwords are stored only in Windows Credential Manager.
- App metadata such as profiles, batches, settings, and execution history are stored under `%LOCALAPPDATA%\SAP Automation\config\`.
- Generated Excel, PDF, and screenshot outputs are stored under `%LOCALAPPDATA%\SAP Automation\exports\`.

Viewing:
- Exported files are viewed through the Files screen in the app or by opening them with standard Windows applications.
- Execution history is viewed through the History screen in the app.

Movement:
- Audit logs move centrally through Windows Event Log forwarding or the client SIEM pipeline.
- Report files are kept local by default and are not automatically uploaded elsewhere by the application.

Deletion:
- Users can delete exported files from the Files screen.
- Users can delete execution history rows from the History screen.
- Users can delete saved profiles and optionally remove the related stored credential.
- A retention cleanup job removes expired local exports, local history, and local debug logs based on configured retention windows.

## Managed Storage Layout

- `%LOCALAPPDATA%\SAP Automation\config\profiles.json`
- `%LOCALAPPDATA%\SAP Automation\config\batches.json`
- `%LOCALAPPDATA%\SAP Automation\config\settings.json`
- `%LOCALAPPDATA%\SAP Automation\config\execution_history.json`
- `%LOCALAPPDATA%\SAP Automation\exports\excel\`
- `%LOCALAPPDATA%\SAP Automation\exports\pdf\`
- `%LOCALAPPDATA%\SAP Automation\exports\screenshots\`
- `%LOCALAPPDATA%\SAP Automation\logs\`

## Retention Defaults

- Exports: 30 days
- Execution history: 90 days
- Local debug logs: 30 days

These values are configurable in the Settings screen.

## Software Packages and Maintenance

End-user prerequisites:
- SAP GUI for Windows
- Signed SAP Automation packaged application

The packaged application bundles its Python runtime dependencies and does not require users to install Python packages separately. The maintained runtime set is:

- `flet`
- `pywin32`
- `pandas`
- `openpyxl`
- `reportlab`
- `keyring`
- `Pillow`
- `apscheduler`

Maintenance approach:
- Build and sign versioned Windows packages centrally
- Keep dependency review on a regular patch cadence
- Rebuild out of cycle for critical security fixes
- Run the included `tools/keyring_smoke_test.py` release smoke test to verify the Windows keyring backend before distribution

## SAP Credential Handling Note

SAP's security guidance disables the historic practice of storing cleartext passwords inside SAP shortcut files. For that reason, this implementation keeps persistent secrets in Windows Credential Manager and uses SAP-supported connection startup without persisting the password to local app files or logs.
