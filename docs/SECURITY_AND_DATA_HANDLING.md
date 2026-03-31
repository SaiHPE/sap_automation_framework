# Security, Audit, and Data Handling

This document describes the current security-relevant behavior of SAP Automation as implemented on March 26, 2026.

Release-readiness controls are tracked in [Application Security and Release Checklist](APPLICATION_SECURITY_AND_RELEASE_CHECKLIST.md). Open or partially implemented hardening work is tracked separately in [Security Hardening Remediation Plan](SECURITY_HARDENING_REMEDIATION_PLAN.md). The supporting manual release artifacts now live in [Release Templates](release_templates/README.md) and [Release Governance](release_governance/README.md).

## 1. Security Model Summary

SAP Automation uses a local-first operating model:
- non-secret app data is stored under `%LOCALAPPDATA%\SAP Automation\`
- stored SAP credentials are kept in Windows Credential Manager
- support logs are written locally
- security-relevant application actions are written to Windows Event Log
- generated report content stays local by default and is not automatically uploaded elsewhere

## 2. Credentials

Supported authentication strategies:
- `existing_session`
- `prompt_password`
- `stored_password`

Credential behavior by mode:

| Strategy | Password persistence | Current behavior |
|----------|----------------------|------------------|
| `existing_session` | None | Application attaches only to an already logged-in SAP session that matches the profile |
| `prompt_password` | None | Password is used for the current login flow only |
| `stored_password` | Windows Credential Manager only | Password is stored and retrieved through `keyring` |

Passwords are not stored in:
- `profiles.json`
- `batches.json`
- `settings.json`
- `execution_history.json`
- local debug logs
- generated Excel/PDF/screenshot files

Credential identifiers use a deterministic service-name pattern:

```text
sap-automation/<profile-name>
```

## 3. Managed Local Storage

Storage root:

```text
%LOCALAPPDATA%\SAP Automation\
```

Current managed files and folders:
- `config\profiles.json`
- `config\batches.json`
- `config\settings.json`
- `config\execution_history.json`
- `exports\excel\`
- `exports\pdf\`
- `exports\screenshots\`
- `logs\`
- `temp\`

What each area contains:
- `config\`: non-secret metadata only
- `exports\`: generated monitoring outputs
- `logs\`: rotating local support logs
- `temp\`: runtime temporary material

## 4. What Data Is Generated and Where It Goes

Generated artifacts:
- Excel exports from `SM50`, `SM51`, `ST06`, or `DB02`
- screenshots of the SAP window
- optional single-run PDF reports
- batch PDF reports

Purpose of those files:
- give the operator evidence of the monitoring transaction results
- preserve local artifacts for review, attachment to internal workflows, or later deletion

Current movement behavior:
- report content is not sent back to SAP
- report content is not automatically emailed, uploaded, synced, or transferred out by the application
- only audit metadata is intended to move centrally, through the client's Windows logging/forwarding environment

## 5. Viewing and Deletion

Viewing:
- exports can be opened from the Files screen or with standard Windows applications
- execution history is viewed in the History screen

Deletion:
- exports can be deleted from the Files screen
- history entries can be deleted from the History screen
- profiles can be deleted from the Connection screen
- stored credentials can be deleted when deleting a profile or changing away from `stored_password`
- retention cleanup deletes expired local exports, history entries, and debug logs

## 6. Retention

Current defaults:
- exports: 30 days
- execution history: 90 days
- local debug logs: 30 days

Current controls:
- retention values are configurable in the Settings screen
- manual cleanup can be triggered from Settings
- scheduled cleanup runs daily at `03:00` through APScheduler

## 7. Audit Logging

### 7.1 Local Support Logging

Support logs are written to rotating files under:

```text
%LOCALAPPDATA%\SAP Automation\logs\
```

These logs are for operational troubleshooting and are separate from the Windows Event Log audit stream.

### 7.2 Windows Event Log

When enabled and available, the application writes structured audit payloads to:
- Windows Event Log
- log name: `Application`
- source: `SAP Automation`

Current audit payload fields:
- `timestamp`
- `action`
- `result`
- `operator_user`
- optional `sap_user`
- optional `system_name`
- optional `system_sid`
- optional `system_host`
- optional `connection_id`
- optional `audit_session_id`
- optional `operation_id`
- optional `transaction_code`
- optional `batch_name`
- optional `artifact_type`
- optional `file_path`
- optional `trigger_mode`
- optional `details`

Additional audit notes:
- the native Windows event user is populated from the operator SID when available
- `operator_user` identifies the Windows account running the app
- `sap_user` identifies the authenticated SAP session user when the event is SAP-scoped
- `audit_session_id` correlates the connect lifecycle and the attached SAP session that follows it
- `operation_id` correlates one interactive transaction run or one batch execution
- the JSON payload remains in Windows Event Log event data; Elastic fielded search requires decoding that JSON downstream

### 7.3 Current Audit Event Catalog

The application currently emits these event types:

| Action | Meaning |
|--------|---------|
| `app_start` | application startup |
| `app_stop` | application shutdown |
| `sap_connect_start` | SAP connection attempt started |
| `sap_connect_end` | SAP connection finished with success or failure |
| `sap_disconnect` | connected SAP session disconnected |
| `profile_save` | profile metadata saved |
| `profile_delete` | profile metadata deleted |
| `credential_store` | credential saved to Windows Credential Manager |
| `credential_delete` | credential deleted from Windows Credential Manager |
| `transaction_start` | single transaction started |
| `transaction_end` | single transaction finished |
| `batch_start` | batch execution started |
| `batch_end` | batch execution finished |
| `export_created` | Excel, PDF, batch PDF, or screenshot succeeded or failed |
| `file_delete` | export file deleted |
| `history_delete` | history row deleted |
| `settings_change` | settings saved |
| `retention_cleanup` | cleanup job completed |

Elastic parsing guidance for `winlog.event_data.param1` is documented in [ELASTIC_PARSE_GUIDE.md](ELASTIC_PARSE_GUIDE.md).

### 7.4 Audit Boundaries

What the application audits:
- its own automated actions
- local artifact creation/deletion
- connection attempts and execution results

What the application does not fully audit:
- every manual action a user performs inside SAP GUI after login
- SAP-side authorization decisions
- SAP server-side business or security events

Those remain SAP and client-environment responsibilities.

## 8. Client Assurance Wording

### Will log retention and storage satisfy IRAP requirements?

Recommended answer:

The application supports an IRAP-aligned operating model for logging, but IRAP alignment depends on the full client environment, not the application alone.

What the application does:
- writes security-relevant events to Windows Event Log
- separates local support logs from the audit stream
- avoids storing passwords in application files

What the client environment still has to do:
- collect Windows Event Logs centrally if required
- retain them according to the client's policy and ASD/ISM obligations
- protect, monitor, and review those centrally retained logs

Important wording note:
- do not describe the application as `IRAP certified`
- describe it as supporting an `IRAP-aligned operating model`
- current ASD system monitoring guidance should be checked by the client for final retention obligations; this application provides the audit events but does not enforce central retention policy

### How is the data stored, viewed, moved, and deleted?

Recommended answer:

Secrets are stored only in Windows Credential Manager. Application metadata is stored locally under `%LOCALAPPDATA%\SAP Automation\config\`. Generated monitoring outputs are stored locally under `%LOCALAPPDATA%\SAP Automation\exports\`. Report content is viewed locally, is not automatically transferred out by the application, and can be deleted manually or through retention cleanup.

### Does this require new software packages? How will this be managed and maintained?

Recommended answer:

End users need SAP GUI for Windows and the packaged SAP Automation executable. They do not need Python or separate library installs. Runtime dependencies are bundled inside the packaged EXE and are maintained through centrally controlled releases, keyring smoke-test validation, checksums, and regular dependency review.

## 9. Client-Environment Dependencies

The security posture described above assumes:
- SAP GUI scripting is enabled on the workstation and in SAP
- the user can access Windows Credential Manager
- the user can write to Windows Event Log, or the configured event source can be used successfully
- `%LOCALAPPDATA%` is writable
- Windows Event Forwarding or SIEM collection is provided by the client if central retention is required

## 10. Explicit Non-Features

The current version does not:
- use Office macros
- rely on Excel VBA
- automatically send reports externally
- persist passwords to local JSON files

## 11. External Guidance

Useful external references for client assurance wording:
- IRAP overview: https://www.cyber.gov.au/business-government/protecting-devices-systems/assessment-evaluation-programs/irap
- ASD Guidelines for system monitoring: https://www.cyber.gov.au/business-government/asds-cyber-security-frameworks/ism/cyber-security-guidelines/guidelines-for-system-monitoring
