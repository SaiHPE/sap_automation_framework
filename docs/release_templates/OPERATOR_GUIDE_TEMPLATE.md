# Operator Guide

## What This Application Does

SAP Automation is a Windows desktop application for running the supported SAP monitoring transactions `SM50`, `SM51`, `ST06`, and `DB02`, then storing outputs locally for operator review.

## What You Need Before Running It

- Windows workstation
- SAP GUI for Windows installed
- Required SAP Logon entry configured
- SAP GUI scripting enabled where required
- A usable SAP session and permissions for the supported transactions

## Authentication Modes

| Strategy | What it means |
|----------|---------------|
| `existing_session` | Attach only to an already logged-in SAP session that matches the saved profile |
| `prompt_password` | Enter SAP credentials during the connection flow for the current run only |
| `stored_password` | Store the SAP password in Windows Credential Manager for reuse |

## Profiles and Credentials

- Profiles store non-secret connection metadata only.
- If `stored_password` strategy is used, the password is stored in Windows Credential Manager, not in the application JSON files.
- Deleting a profile or switching away from `stored_password` should remove the stored credential for that profile.

## Outputs and Storage

Managed application data is stored under:

```text
%LOCALAPPDATA%\SAP Automation\
```

Common locations:
- `config\` for application metadata
- `exports\excel\` for Excel exports
- `exports\pdf\` for PDF reports
- `exports\screenshots\` for screenshots
- `logs\` for local troubleshooting logs

## Viewing and Deletion

- Open generated files from the Files view or with standard Windows applications.
- Delete files from the Files view when no longer needed.
- Delete execution history rows from the History view.
- Use the Settings screen to review retention settings and trigger cleanup if required.

## Audit Behavior

- When enabled and available, the application writes its own automation events to Windows Event Log with source `SAP Automation`.
- The application does not fully audit every manual SAP GUI action after login.

## Known Operating Limits

- Scheduled runs depend on SAP GUI and a usable logged-in SAP session.
- Central log retention and SIEM integration are outside the application and depend on the client environment.
- Only the supported transactions `SM50`, `SM51`, `ST06`, and `DB02` are in scope.

## Support

Record release-specific support contacts in the support responsibility matrix delivered with the release.
