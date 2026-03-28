# Current State and Limitations

This document records the actual current state of the SAP Automation application on March 26, 2026.

It is intentionally direct about:
- what works now
- what was fixed recently
- what is still limited or environment-dependent
- what is not implemented

## 1. What Is Working in the Current Version

### 1.1 Application Shell

Working now:
- Flet desktop application starts successfully
- dashboard, batches, and settings views are wired into the main shell
- application startup and shutdown emit audit events

### 1.2 SAP Connection

Working now:
- SAP landscape entries are loaded from `SAPUILandscape.xml`
- nested SAP landscape include files are parsed
- profiles can be saved and deleted
- auth strategies `existing_session`, `prompt_password`, and `stored_password` are supported
- stored credentials use Windows Credential Manager when available
- the connection flow launches or attaches to SAP GUI through the SAP scripting engine
- the application can attach to an already logged-in session for the selected SAP system
- connection state is tracked by connection metadata instead of a cross-thread COM object

### 1.3 Transactions

Working now:
- `SM50` can be started and exported
- `SM51` can be started and exported
- `ST06` can be started and exported
- `DB02` can be started and exported
- single interactive runs can produce:
  - Excel
  - screenshot
  - optional PDF
- execution history is written for interactive runs

### 1.4 Batch Execution

Working now:
- batches can be created, saved, edited, deleted, and run manually
- batches can be scheduled at multiple daily times
- scheduled jobs reload on app start
- batch runs create history entries and a consolidated PDF report

### 1.5 Files, History, Retention, and Settings

Working now:
- exports are stored in managed local folders
- files can be opened or deleted from the UI
- history entries can be deleted from the UI
- retention settings can be changed in the UI
- manual cleanup can be triggered from Settings
- daily cleanup is scheduled at `03:00`

### 1.6 Security and Audit

Working now:
- keyring backend health is checked at startup
- Windows Event Log audit integration is initialized at startup
- security-relevant app actions emit audit events when audit logging is available
- local debug logs rotate daily

### 1.7 Packaging and Delivery

Working now:
- PyInstaller builds the main EXE
- PyInstaller builds the keyring smoke-test EXE
- the packaged smoke test validates Windows Credential Manager round-trip behavior
- SHA-256 checksums are generated for release artifacts
- `pyproject.toml` and `uv.lock` define the reviewed dependency input
- release evidence tooling generates dependency manifests, vulnerability scan output, and SBOM files
- GitHub Actions exists for lock verification, linting, tests, release evidence generation, executable build, and GitHub Release publication

## 2. What Was Fixed in the Current Hardening / Stabilization Cycle

These issues were present in earlier iterations and were corrected in the current codebase.

| Issue | Impact | Current status |
|------|--------|----------------|
| Passwords persisted in local config | security weakness | fixed by moving stored credentials to Windows Credential Manager |
| Repo-local config/report paths | data placement inconsistency | fixed by moving app-owned storage to `%LOCALAPPDATA%\SAP Automation\` |
| Connect flow could block UI | Flet app could appear frozen or `Not Responding` | fixed by moving connect flow to a background thread |
| SAP scripting engine handled incorrectly | errors like `'function' object has no attribute 'Children'` | fixed in SAP GUI scripting engine resolution |
| Connection flow could open SAP Shortcut Properties dialog | wrong login behavior | fixed by using `OpenConnection(...)` plus live login screen handling instead of relying on the shortcut dialog path |
| COM session object reused across threads | errors like `<unknown>.StartTransaction` | fixed by reacquiring a fresh SAP session in the current thread |
| Stale docs claimed extra features such as email and extra transactions | documentation mismatch | fixed by replacing stale docs with current-source-of-truth docs |

## 3. Environment Problems That Are Not Application Bugs

These can still cause failures even when the application code is behaving correctly:
- SAP GUI scripting disabled on the client or SAP server
- SAP application server parameter `sapgui/user_scripting` not enabled in `RZ11` or the server profile; this can allow SAP Logon to open while exposing no scriptable session to automation
- SAP Logon entry missing on the workstation
- client-side hostname, DNS, SAProuter, or landscape resolution issues
- Windows Credential Manager unavailable or blocked by policy
- Windows Event Log unavailable or not writable in the user context
- no logged-in SAP session available for a scheduled batch

## 4. Known Limitations in the Current Version

### 4.1 Functional Limitations

- Only `SM50`, `SM51`, `ST06`, and `DB02` are implemented.
- There is no email notification feature in the current application.
- There is no Office automation or VBA macro usage.
- There is no database backend; metadata is stored in JSON files.
- There is no web interface.

### 4.2 SAP Runtime Limitations

- If SAP opens but login is not completed within the connection timeout, the app asks the user to finish login and click `Connect` again.
- Client-side SAP GUI scripting being enabled is not by itself sufficient; the target SAP system must also have `sapgui/user_scripting` enabled server-side for the session to be scriptable.
- Scheduled execution currently depends on SAP GUI already being available with a usable logged-in session.
- The scheduler service may fall back to the first available SAP session rather than opening a new authenticated session for a specific profile.
- The application audits automation actions, not every manual SAP action a user performs after login.

### 4.3 Engineering / Validation Limitations

- There is no automated end-to-end SAP regression suite.
- Current automated validation includes Ruff, mypy, pytest, packaging checks, and the keyring smoke test.
- Code signing still depends on runner-side signing material and is not validated locally in this repository.
- There is no separate launcher wrapper in the repository; source runs are expected through `uv run python -m src.presentation.flet`.

## 5. Unsupported or Removed Expectations

The following should not be described as current features:
- SMTP email delivery
- automated external transfer of generated reports
- transactions such as `SM37`, `SM21`, or `ST22`
- browser-based deployment
- Office macro integration

## 6. Current Audit Coverage

The current app audits these categories of events:
- application start and stop
- SAP connect start and end
- profile save and delete
- credential save and delete
- transaction start and end
- batch start and end
- export creation
- artifact deletion
- history deletion
- settings changes
- retention cleanup

Interactive SAP GUI activity outside the automation workflow is not fully captured by the application and must be covered by SAP and client controls.

## 7. Current Deployment Reality

The intended client deployment model is:
- signed packaged `SAP_Automation.exe`
- SAP GUI for Windows already installed
- no Python installation required for end users

The current support lifecycle is:
- centrally built packaged releases
- locked dependency inputs reviewed through committed lock files
- urgent rebuilds for critical security issues
- release validation with keyring smoke test, dependency evidence, and checksum generation

## 8. Recommended Client Positioning

Accurate positioning for the current version:
- a local SAP monitoring automation tool
- scoped to operational monitoring transactions only
- no automatic outbound transfer of generated report content
- Windows Credential Manager for stored SAP secrets
- Windows Event Log for application audit events

Inaccurate positioning to avoid:
- `IRAP certified`
- `full SAP audit platform`
- `general-purpose SAP data extraction suite`
- `email-enabled monitoring platform`
