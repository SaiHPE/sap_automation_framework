# SAP Automation Architecture

This document describes the current runtime architecture of SAP Automation as implemented in the codebase on March 27, 2026.

## 1. Architectural Summary

SAP Automation is a Windows desktop application built with Python and Flet. It automates a narrow set of SAP GUI monitoring transactions through SAP GUI Scripting, stores non-secret application data under `%LOCALAPPDATA%\SAP Automation\`, stores secrets in Windows Credential Manager, and writes audit events to Windows Event Log when that integration is enabled and available.

The active runtime is structured around:
- a Flet presentation layer
- a thin application facade backed by focused application services
- small domain models and transaction definitions
- infrastructure adapters for SAP, files, scheduling, credentials, and auditing
- a single composition root that wires the concrete adapters together

## 2. Layered Model

```text
+----------------------------------+
| Presentation                     |
| src/presentation/flet            |
+----------------+-----------------+
                 |
                 v
+----------------------------------+
| Application                      |
| src/application                  |
| - facade.py                      |
| - services.py                    |
| - ports.py                       |
| - runtime.py                     |
+----------------+-----------------+
                 |
                 v
+----------------------------------+
| Domain                           |
| src/domain                       |
| - models.py                      |
| - transactions.py                |
+----------------+-----------------+
                 ^
                 |
+----------------------------------+
| Infrastructure                   |
| src/infrastructure               |
| - repositories.py                |
| - sap_gateway.py                 |
| - file_gateway.py                |
| - scheduler_gateway.py           |
| - credential_store.py            |
| - audit_sink.py                  |
| - factory.py                     |
+----------------------------------+
```

Supporting modules:
- `src/core/` contains low-level Windows and SAP GUI helpers used by infrastructure adapters.
- `src/export/` contains Excel/PDF export helpers used during transaction and batch execution.
- `src/config/` contains JSON load/save helpers used by repositories.
- `src/utils/` contains constants, logging, and audit utilities.

Boundary rules enforced by the codebase:
- `domain` must not depend on `infrastructure` or `presentation`
- `application` must not depend on `presentation`
- `presentation` interacts with application behavior through `ApplicationFacade`
- `infrastructure.factory.create_application()` is the composition root for concrete wiring

## 3. Module Responsibilities

### 3.1 Presentation Layer

`src/presentation/flet/app.py`
- builds the desktop shell
- composes dashboard, batch, and settings views
- creates the runtime and starts scheduler orchestration
- emits application lifecycle audit events

`src/presentation/flet/runtime.py`
- translates UI actions into application-facade calls
- updates observable stores from `WorkspaceSnapshot`
- keeps Flet threading concerns out of the application layer

`src/presentation/flet/stores.py`
- holds observable view-model state for the shell, connection, transactions, batches, files, history, and settings

`src/presentation/flet/layout.py`, `theme.py`, `widgets.py`, `colors.py`
- provide layout rules, theme tokens, and reusable presentation helpers

### 3.2 Application Layer

`src/application/facade.py`
- is the presentation-facing API
- keeps a stable method surface for the Flet runtime
- delegates behavior to focused services instead of owning orchestration details directly

`src/application/services.py`
- `WorkspaceService` builds read models and owns file/history actions
- `ProfileService` owns profile persistence, credential flows, and SAP connect/disconnect behavior
- `TransactionService` owns single-transaction execution and history recording
- `BatchService` owns batch persistence, scheduling, batch execution, and batch report creation
- `OperationsService` owns settings persistence and retention cleanup

`src/application/ports.py`
- defines the repository and gateway contracts used by the application layer

`src/application/runtime.py`
- stores the current connected execution context without sharing live COM objects across threads

### 3.3 Domain Layer

`src/domain/models.py`
- defines profiles, batches, settings, history entries, execution context, file records, transaction results, and workspace snapshots

`src/domain/transactions.py`
- defines the supported transaction catalog and validation helpers

### 3.4 Infrastructure Layer

`src/infrastructure/factory.py`
- assembles the concrete application graph
- creates shared repositories, gateways, audit sink, and runtime session
- wires services into `ApplicationFacade`

`src/infrastructure/repositories.py`
- persists profiles, batches, settings, and history as JSON under the managed config directory

`src/infrastructure/credential_store.py`
- stores profile passwords in Windows Credential Manager through `keyring`

`src/infrastructure/audit_sink.py`
- translates application audit calls into the Windows Event Log helper

`src/infrastructure/file_gateway.py`
- owns managed export folders, file listing, opening, and retention deletion

`src/infrastructure/scheduler_gateway.py`
- wraps APScheduler for daily batch jobs and cleanup jobs

`src/infrastructure/sap_gateway.py`
- is the SAP GUI scripting adapter
- attaches to existing sessions or performs login when the selected strategy allows it
- runs transactions, captures screenshots, and builds optional single-run PDFs

`src/infrastructure/sap/transactions/`
- contains transaction-specific exporters for `SM50`, `SM51`, `ST06`, and `DB02`

### 3.5 Supporting Integration Modules

`src/core/sap_utils.py`
- reads SAP Logon landscape XML files, including nested includes
- launches SAP Logon when needed
- discovers and matches scriptable SAP GUI connections and sessions

`src/core/screenshot.py`
- captures SAP windows using Windows APIs

`src/export/pdf.py`
- builds single-run PDF reports and consolidated batch PDF reports

`src/config/loader.py`
- provides shared JSON load/save helpers for repository persistence

`src/utils/audit.py`
- builds structured audit payloads
- manages scoped audit context and Windows Event Log writes

`src/utils/logging_config.py`
- configures rotating local debug logs

`src/utils/constants.py`
- defines managed storage paths, runtime constants, and supported directories

## 4. Runtime Flows

### 4.1 Startup Flow

```text
Flet app starts
  -> infrastructure.factory.create_application() assembles facade + services + adapters
  -> FletRuntime.bootstrap() requests WorkspaceSnapshot from ApplicationFacade
  -> snapshot seeds observable stores for profiles, batches, history, health, and settings
  -> ApplicationFacade.start_scheduler() restores batch schedules and the daily cleanup job
```

### 4.2 Profile Connection Flow

```text
User selects saved profile
  -> FletRuntime calls ApplicationFacade.connect_profile(...)
  -> ProfileService loads the profile and validates its login strategy
  -> existing_session uses an already logged-in matching SAP session
  -> prompt_password uses a password provided for that connection attempt only
  -> stored_password loads the password from Windows Credential Manager
  -> SapGuiGateway attaches or logs in through SAP GUI scripting
  -> RuntimeSession stores only the safe execution context metadata
```

### 4.3 Single Transaction Flow

```text
User clicks Run Transaction
  -> FletRuntime builds RunRequest
  -> TransactionService resolves the active profile from RuntimeSession
  -> SapGuiGateway reacquires a scriptable SAP session in the current thread
  -> transaction-specific exporter creates Excel output
  -> optional screenshot and optional PDF are generated
  -> HistoryRepository stores a HistoryEntry
  -> FletRuntime refreshes files and history stores
```

### 4.4 Batch Flow

```text
User saves or runs batch
  -> BatchService validates profile and transaction selections
  -> scheduler jobs are created or reloaded from saved schedule times
  -> manual run requires the matching active profile to be connected
  -> scheduled run executes through the scheduler callback
  -> each transaction result is recorded in history
  -> a consolidated batch PDF is attempted after the run
  -> batch audit events are emitted through the audit sink
```

### 4.5 Retention Flow

```text
User saves settings or cleanup runs on schedule
  -> OperationsService persists Settings
  -> audit integration is reinitialized from the saved settings
  -> cleanup removes aged exports, logs, and history entries
  -> summary counts are recorded through the audit sink
```

## 5. Storage Model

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

Passwords are intentionally excluded from JSON storage. Stored credentials live in Windows Credential Manager.

## 6. External Dependencies

Runtime dependencies:
- `apscheduler`
- `flet`
- `keyring`
- `openpyxl`
- `pandas`
- `Pillow`
- `pywin32`
- `reportlab`

Platform assumptions:
- Windows 10 or Windows 11
- SAP GUI for Windows with scripting enabled on both the client and the target SAP system

## 7. Quality Gates

The repository now relies on automated local and CI quality gates:
- `ruff format --check .`
- `ruff check .`
- `mypy src tests`
- `pytest`
- `pre-commit run --all-files`

These gates are part of the intended engineering workflow, not optional cleanup steps.
