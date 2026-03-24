# SAP Automation Framework - High-Level Design (HLD)

> Historical note: portions of this design describe the earlier storage model. For current credential handling, retention, and managed-path behavior, use [Security and Data Handling](SECURITY_AND_DATA_HANDLING.md). For release packaging guidance, use [Release Process](RELEASE_PROCESS.md).

## 1. Executive Summary

The SAP Automation Framework is a Windows desktop application that automates SAP GUI transactions, providing batch processing, scheduling, and reporting capabilities. This document describes the high-level design decisions and system structure.

---

## 2. System Context

```
┌─────────────────────────────────────────────────────────────────┐
│                         USER                                     │
│                  (SAP Administrator/Analyst)                     │
└─────────────────────────────────┬───────────────────────────────┘
                                  │
                    ┌─────────────▼─────────────┐
                    │   SAP Automation Tool     │
                    │   (Desktop Application)   │
                    └─────────────┬─────────────┘
                                  │
          ┌───────────────────────┼───────────────────────┐
          │                       │                       │
┌─────────▼─────────┐   ┌─────────▼─────────┐   ┌─────────▼─────────┐
│     SAP GUI       │   │   File System     │   │   SMTP Server     │
│   (via COM API)   │   │  (Reports/Config) │   │  (Notifications)  │
└───────────────────┘   └───────────────────┘   └───────────────────┘
```

---

## 3. Module Overview

### 3.1 Presentation Module (`src/gui/`)

**Purpose**: User interface for all interactions

| Component | Responsibility |
|-----------|----------------|
| `app.py` | Main application entry, navigation, layout |
| `state.py` | Centralized application state management |
| `views/connection.py` | SAP connection management |
| `views/transaction.py` | Single transaction execution |
| `views/batches.py` | Batch creation, scheduling, execution |
| `views/files.py` | File browser for exports |
| `views/history.py` | Execution history log |
| `views/settings.py` | SMTP configuration |
| `components/status_bar.py` | Status messages, progress bar |

### 3.2 Service Module (`src/services/`)

**Purpose**: Background processing and orchestration

| Component | Responsibility |
|-----------|----------------|
| `batch_runner.py` | Execute batch of transactions, collect results |
| `scheduler.py` | APScheduler integration, cron-based scheduling |

### 3.3 Core Module (`src/core/`)

**Purpose**: SAP integration and utilities

| Component | Responsibility |
|-----------|----------------|
| `sap_utils.py` | Read SAP Logon connections and resolve connection identities |
| `screenshot.py` | Capture SAP GUI window screenshots |
| `session.py` | SAP session utilities |

### 3.4 Transaction Module (`src/transactions/`)

**Purpose**: Transaction-specific automation logic

| Component | Responsibility |
|-----------|----------------|
| `sm50.py` | SM50 (Work Process Overview) data extraction |
| *(future)* | SM37, SM21, ST22 implementations |

### 3.5 Export Module (`src/export/`)

**Purpose**: Data export to various formats

| Component | Responsibility |
|-----------|----------------|
| `excel.py` | DataFrame to Excel export |
| `pdf.py` | PDF report generation (single + batch) |
| `email.py` | SMTP email with attachments |

### 3.6 Configuration Module (`src/config/`)

**Purpose**: Configuration persistence

| Component | Responsibility |
|-----------|----------------|
| `loader.py` | Generic JSON read/write |
| `settings.py` | Application settings (SMTP, defaults) |
| `profiles.py` | SAP connection profiles |
| `batches.py` | Batch definitions |

---

## 4. Key Design Decisions

### 4.1 GUI Framework: Flet

**Decision**: Use Flet instead of Tkinter, PyQt, or web frameworks

**Rationale**:
- Modern Flutter-based UI with dark theme support
- Single Python file, no HTML/CSS/JS needed
- Desktop-native feel with minimal dependencies
- Built-in support for async operations

### 4.2 SAP Integration: win32com + SAP GUI Scripting OpenConnection

**Decision**: Use Windows COM API with SAP GUI Scripting `OpenConnection`

**Rationale**:
- Direct SAP GUI Scripting access
- No third-party SAP libraries required
- Open SAP Logon entries by their configured description
- Detect connection failures synchronously from the scripting API
- Full control over SAP sessions

### 4.3 State Management: Centralized AppState

**Decision**: Single state object passed to all views

**Rationale**:
- Avoids prop drilling
- Easy cross-view communication via callbacks
- Simplifies testing and debugging
- Follows Redux-like pattern

### 4.4 Configuration: JSON Files

**Decision**: Use JSON files for all configuration

**Rationale**:
- No database setup required
- Human-readable and editable
- Git-friendly for version control
- Sufficient for single-user desktop app

### 4.5 Scheduling: APScheduler

**Decision**: Use APScheduler BackgroundScheduler

**Rationale**:
- Battle-tested Python scheduling library
- Supports cron expressions
- In-memory job store (sufficient for desktop app)
- Non-blocking background execution

---

## 5. Integration Points

### 5.1 SAP GUI Integration

```
Application  →  win32com.client  →  SAPGUI.exe  →  SAP Server
     │
     └── GuiApplication.OpenConnection("<SAP Logon entry>", True)
```

**Prerequisites**:
- SAP GUI 7.70+ installed
- Scripting enabled in SAP GUI Options
- User has scripting permissions in SAP

### 5.2 Email Integration

```
Application  →  smtplib (TLS)  →  SMTP Server  →  Recipients
```

**Supported**:
- Any SMTP server (port 587 with STARTTLS)
- Gmail, Outlook, corporate Exchange

### 5.3 File System

| Path | Purpose |
|------|---------|
| `%LOCALAPPDATA%\SAP Automation\config\` | JSON configuration files |
| `%LOCALAPPDATA%\SAP Automation\exports\excel\` | Excel exports |
| `%LOCALAPPDATA%\SAP Automation\exports\pdf\` | PDF reports |
| `%LOCALAPPDATA%\SAP Automation\exports\screenshots\` | SAP screenshots |
| `%LOCALAPPDATA%\SAP Automation\logs\` | Application logs |

---

## 6. Scalability Considerations

| Aspect | Current | Future |
|--------|---------|--------|
| Users | Single | Multi-user via web interface |
| Storage | JSON files | SQLite/PostgreSQL |
| Scheduler | In-memory | Redis-backed persistent |
| Deployment | Local | Docker + Windows Server |

---

## 7. Error Handling Strategy

### 7.1 SAP Connection Errors
- Timeout after 30 seconds
- Display error in status bar
- Log to application logs

### 7.2 Transaction Errors
- Mark transaction as "Error" in batch results
- Continue with remaining transactions
- Include error in PDF report

### 7.3 Email Failures
- Log warning but don't fail batch
- PDF report still generated locally

### 7.4 Scheduler Errors
- Trigger failure alert email
- Log exception with stack trace
- Job remains scheduled for next run

---

## 8. Non-Functional Requirements

| Requirement | Target |
|-------------|--------|
| Startup time | < 3 seconds |
| Transaction execution | < 30 seconds per transaction |
| PDF generation | < 5 seconds |
| Memory usage | < 200 MB |
| Supported Windows | 10, 11, Server 2019+ |
