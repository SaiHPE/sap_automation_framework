# SAP Automation Architecture

This document describes the current runtime architecture of SAP Automation as implemented in the codebase on March 26, 2026.

## 1. Architectural Summary

SAP Automation is a Windows desktop application built with Python and Flet. It automates a narrow set of SAP GUI monitoring transactions through SAP GUI Scripting, stores non-secret application data under `%LOCALAPPDATA%\SAP Automation\`, stores credentials in Windows Credential Manager, and writes application audit events to Windows Event Log.

The application is designed around:
- a local desktop UI
- Windows-only SAP GUI automation through COM
- local export generation
- local JSON-backed metadata
- OS-native credential and audit integrations

## 2. Current System Scope

Supported end-user functions:
- connect to SAP using a configured SAP Logon entry
- authenticate with `manual`, `stored_credential`, or `sso`
- run `SM50`, `SM51`, `ST06`, and `DB02`
- create Excel exports, screenshots, and optional PDF reports
- create and run scheduled batches
- browse and delete exports
- browse and delete history
- configure retention and Windows Event Log auditing

Not part of the current runtime architecture:
- SMTP/email notifications
- Office automation or VBA macros
- database storage
- browser/web deployment

## 3. Top-Level Component Model

```text
+---------------------------+
| Flet Desktop UI           |
| src/gui/app.py            |
+------------+--------------+
             |
             v
+---------------------------+
| AppState                  |
| src/gui/state.py          |
+------------+--------------+
             |
   +---------+---------+-------------------+------------------+
   |                   |                   |                  |
   v                   v                   v                  v
+--------+      +-------------+     +-------------+    +-------------+
| Views  |      | Services    |     | Core        |    | Config      |
| gui/   |      | services/   |     | core/       |    | config/     |
+--------+      +-------------+     +-------------+    +-------------+
   |                   |                   |                  |
   +-------------------+-------------------+------------------+
                       |
                       v
              +--------------------+
              | Exports / Logging  |
              | export/, utils/    |
              +--------------------+
                       |
        +--------------+-----------------------------+
        |              |              |              |
        v              v              v              v
   SAP GUI       Credential      Windows Event    Local file
   Scripting     Manager         Log              system
```

## 4. Module Responsibilities

### 4.1 UI Layer

`src/gui/app.py`
- builds the desktop shell
- wires dashboard, batches, and settings views
- initializes state and scheduler
- emits application lifecycle audit events

`src/gui/state.py`
- holds shared runtime state
- loads profiles, SAP landscape entries, settings, history, keyring status, and audit status
- avoids sharing live COM session objects across threads

`src/gui/views/connection.py`
- profile selection and save/delete
- auth mode handling
- SAP connect flow
- secure credential store/delete operations

`src/gui/views/transaction.py`
- interactive execution of `SM50`, `SM51`, `ST06`, and `DB02`
- reacquires a fresh SAP session in the current thread before calling `StartTransaction`

`src/gui/views/batches.py`
- batch create/edit/delete
- manual `Run Now`
- schedule-time selection and scheduler integration

`src/gui/views/files.py`
- browse exports under managed folders
- open files/folders locally
- delete exports and clear history references

`src/gui/views/history.py`
- browse execution history
- delete history entries

`src/gui/views/settings.py`
- retention settings
- Windows Event Log audit enable/disable
- keyring and audit health display
- manual cleanup trigger

### 4.2 Core Integration Layer

`src/core/sap_utils.py`
- reads SAP Logon landscape XML files, including nested includes
- launches SAP Logon when needed
- attaches to SAP GUI scripting engine through COM
- matches connections and sessions to the selected SAP Logon entry

`src/core/credentials.py`
- keyring backend validation
- deterministic credential reference naming
- password store/get/delete through Windows Credential Manager

`src/core/screenshot.py`
- captures SAP windows using Windows APIs
- falls back to foreground capture when `PrintWindow` is insufficient

### 4.3 Transaction Layer

`src/transactions/sm50.py`
- tries SAP native spreadsheet export first
- falls back to grid extraction or clipboard extraction

`src/transactions/sm51.py`
- tries VBS-style export button workflow first
- falls back to SAP native export, then manual extraction

`src/transactions/st06.py`
- handles `ST06` operating system monitor exports
- tries SAP-native export flows first
- falls back to manual grid or clipboard extraction when needed

`src/transactions/db02.py`
- navigates `DB02` to `Space -> Databases`
- tries the native Excel export flow first
- falls back to grid or clipboard extraction with control snapshot logging for troubleshooting

### 4.4 Service Layer

`src/services/batch_runner.py`
- runs batch transactions in a worker thread
- reacquires COM/SAP session in the running thread
- builds batch PDF output
- records history and batch audit events

`src/services/scheduler.py`
- starts APScheduler background scheduler
- restores configured schedules on startup
- triggers daily retention cleanup at `03:00`

`src/services/history_service.py`
- stores execution history in JSON
- prunes old entries and clears deleted artifact references

`src/services/retention.py`
- deletes expired exports and logs
- prunes expired history entries
- emits cleanup audit events

### 4.5 Config and Utility Layer

`src/config/loader.py`
- JSON load/save helpers under managed config paths

`src/config/profiles.py`
- non-secret profile metadata persistence

`src/config/batches.py`
- batch definition persistence

`src/config/settings.py`
- retention and audit settings persistence

`src/utils/audit.py`
- structured audit payloads
- Windows Event Log integration
- operator SID resolution and scoped audit correlation

`src/utils/logging_config.py`
- rotating local debug log configuration

`src/utils/constants.py`
- managed storage paths
- runtime constants and timeouts

## 5. External Dependencies

Runtime dependencies:
- `flet`
- `pywin32`
- `pandas`
- `openpyxl`
- `reportlab`
- `keyring`
- `Pillow`
- `apscheduler`

External platform dependencies:
- Windows 10 or Windows 11
- SAP GUI for Windows with scripting enabled

The packaged EXE bundles the Python runtime dependencies. End users do not install Python packages separately.

## 6. Storage Model

Managed storage root:

```text
%LOCALAPPDATA%\SAP Automation\
```

Current storage layout:
- `config\profiles.json`
- `config\batches.json`
- `config\settings.json`
- `config\execution_history.json`
- `exports\excel\`
- `exports\pdf\`
- `exports\screenshots\`
- `logs\`
- `temp\`

Secrets are intentionally excluded from JSON storage. Passwords are stored only in Windows Credential Manager.

## 7. Runtime Flows

### 7.1 SAP Connection Flow

```text
User selects profile/system
  -> ConnectionView resolves selected SAP Logon entry
  -> App attaches to running SAP GUI scripting engine or launches SAP Logon
  -> If a matching logged-in session already exists, app attaches to it
  -> Otherwise app opens the selected SAP Logon entry with OpenConnection(...)
  -> Manual/stored modes populate login fields when the SAP login screen is present
  -> App polls for a logged-in session until timeout
  -> App stores connection metadata and an audit_session_id in state
```

Operational note:
- The client-side SAP GUI checkbox alone is not sufficient for automation.
- The SAP application server must also expose scripting for the target system. During HP1 troubleshooting on March 24, 2026, the root cause was that `sapgui/user_scripting` was not enabled in `RZ11`.
- When that parameter is not enabled, SAP Logon may still open normally, but the scripting COM layer may expose no usable sessions and can report the connection as server-disabled.

### 7.2 Interactive Transaction Flow

```text
User clicks Run Transaction
  -> TransactionView reacquires a fresh SAP session in the current thread
  -> operation_id is created for the run
  -> session.StartTransaction(tcode)
  -> transaction handler exports Excel
  -> screenshot capture runs if enabled
  -> PDF generation runs if enabled
  -> history entry is written
  -> audit events are emitted with inherited session/system/run context
```

### 7.3 Batch Flow

```text
User saves batch
  -> batches.json updated
  -> APScheduler jobs created if schedule enabled

Manual Run Now / scheduled trigger
  -> batch_runner reacquires SAP session
  -> operation_id is created for the batch run
  -> each transaction is executed in sequence
  -> per-transaction audit events are emitted inside the batch scope
  -> screenshots and Excel outputs collected
  -> consolidated batch PDF generated
  -> history updated
  -> batch audit events emitted
```

### 7.4 Audit Flow

```text
Application action
  -> src/utils/audit.py builds structured JSON payload
  -> operator SID is attached to the Windows Event Log write
  -> local logger writes support log line
  -> Windows Event Log write occurs when enabled and available
  -> Filebeat / Elastic can decode event_data.param1 into sap_audit.* fields
  -> client environment may forward Windows Event Log events centrally
```

## 8. Design Constraints

The current architecture depends on:
- Windows COM behavior for SAP GUI scripting
- SAP GUI scripting being enabled on the workstation and in SAP
- a live user session for SAP GUI automation
- workstation-level access to Windows Credential Manager and Windows Event Log

The architecture deliberately avoids:
- storing secrets in app-owned files
- automatic outbound transfer of generated report content
- reusing COM session objects across threads

## 9. Architecture-Level Limitations

- The application is Windows-only.
- Scheduled execution requires SAP GUI and an available logged-in SAP session at runtime.
- The scheduler service currently falls back to the first available SAP session when it cannot use an active UI-selected connection.
- Audit logging covers the automation framework's actions, not every manual SAP GUI action performed after login.
- There is no automated test suite beyond the build-time keyring smoke test and manual validation.
