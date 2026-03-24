# SAP Automation Framework - Architecture Document

> Historical note: this document contains pre-hardening architecture details. For current credential storage, managed paths, retention, and assurance wording, use [Security and Data Handling](SECURITY_AND_DATA_HANDLING.md). For packaged build guidance, use [Release Process](RELEASE_PROCESS.md).

## 1. Overview

The SAP Automation Framework is a desktop application built with Python and Flet that automates SAP GUI transactions, extracts data, generates reports, and sends email notifications.

### 1.1 Purpose
- Automate repetitive SAP transactions (SM50, SM37, SM21, ST22)
- Extract transaction data to Excel
- Capture SAP window screenshots
- Generate consolidated PDF reports
- Send automated email notifications
- Schedule batch execution

### 1.2 Key Features
- **GUI-based** - Modern dark-themed desktop interface
- **Batch Processing** - Group transactions into batches
- **Scheduling** - Run batches on daily schedules
- **Multi-format Export** - Excel, PDF, Screenshots
- **Email Integration** - SMTP-based notifications

---

## 2. System Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                        PRESENTATION LAYER                        │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐              │
│  │ Dashboard   │  │  Batches    │  │  Settings   │              │
│  │   View      │  │    View     │  │    View     │              │
│  └─────────────┘  └─────────────┘  └─────────────┘              │
│                         │                                        │
│  ┌──────────────────────┴──────────────────────────────────┐    │
│  │                    AppState (State Management)           │    │
│  └──────────────────────────────────────────────────────────┘    │
└─────────────────────────────────────────────────────────────────┘
                              │
┌─────────────────────────────┴───────────────────────────────────┐
│                        SERVICE LAYER                             │
│  ┌─────────────────┐  ┌─────────────────┐  ┌─────────────────┐  │
│  │  Batch Runner   │  │    Scheduler    │  │  Transactions   │  │
│  │                 │  │  (APScheduler)  │  │   (SM50 etc)    │  │
│  └─────────────────┘  └─────────────────┘  └─────────────────┘  │
└─────────────────────────────────────────────────────────────────┘
                              │
┌─────────────────────────────┴───────────────────────────────────┐
│                         CORE LAYER                               │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐              │
│  │  SAP Utils  │  │  Screenshot │  │   Session   │              │
│  │             │  │   Capture   │  │  (win32com) │              │
│  └─────────────┘  └─────────────┘  └─────────────┘              │
└─────────────────────────────────────────────────────────────────┘
                              │
┌─────────────────────────────┴───────────────────────────────────┐
│                        EXPORT LAYER                              │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐              │
│  │    Excel    │  │     PDF     │  │    Email    │              │
│  │  (pandas)   │  │ (reportlab) │  │  (smtplib)  │              │
│  └─────────────┘  └─────────────┘  └─────────────┘              │
└─────────────────────────────────────────────────────────────────┘
                              │
┌─────────────────────────────┴───────────────────────────────────┐
│                       CONFIG LAYER                               │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐              │
│  │   Loader    │  │  Profiles   │  │   Batches   │              │
│  │   (JSON)    │  │             │  │             │              │
│  └─────────────┘  └─────────────┘  └─────────────┘              │
└─────────────────────────────────────────────────────────────────┘
                              │
┌─────────────────────────────┴───────────────────────────────────┐
│                      EXTERNAL SYSTEMS                            │
│  ┌─────────────────────┐  ┌─────────────────────────────────┐   │
│  │      SAP GUI        │  │         SMTP Server             │   │
│  │ (via COM scripting) │  │    (Email notifications)        │   │
│  └─────────────────────┘  └─────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────────┘
```

---

## 3. Technology Stack

| Layer | Technology | Purpose |
|-------|------------|---------|
| GUI Framework | Flet 0.80+ | Desktop UI with Flutter backend |
| SAP Integration | win32com | SAP GUI Scripting API |
| Data Processing | pandas | DataFrame manipulation |
| PDF Generation | ReportLab | PDF reports with tables/images |
| Scheduling | APScheduler | Background job scheduling |
| Email | smtplib | SMTP email with attachments |
| Storage | JSON files | Configuration persistence |

---

## 4. Component Diagram

```
                    ┌────────────────────────┐
                    │      run_gui.bat       │
                    │    (Entry Point)       │
                    └───────────┬────────────┘
                                │
                    ┌───────────▼────────────┐
                    │      src/gui/app.py    │
                    │    (Main Application)  │
                    └───────────┬────────────┘
                                │
        ┌───────────────────────┼───────────────────────┐
        │                       │                       │
┌───────▼───────┐       ┌───────▼───────┐       ┌───────▼───────┐
│   Views       │       │   State       │       │  Components   │
│ - connection  │       │  (AppState)   │       │ - status_bar  │
│ - transaction │       └───────────────┘       └───────────────┘
│ - files       │               │
│ - history     │               │
│ - settings    │       ┌───────▼───────┐
│ - batches     │       │   Services    │
└───────────────┘       │ - scheduler   │
                        │ - batch_runner│
                        └───────────────┘
```

---

## 5. Data Flow

Current implementation note:
- Active builds write history and generated artifacts under `%LOCALAPPDATA%\SAP Automation\`, not repo-local `config/` or `reports/` folders.

### 5.1 Manual Transaction Execution
```
User → Click "Run Transaction" → TransactionView
  → Execute via win32com → SAP GUI
  → Capture Screenshot → PIL/pyautogui
  → Extract Data → pandas DataFrame
  → Export Excel → reports/excel/
  → Generate PDF → reports/pdf/
  → Update History → config/execution_history.json
```

### 5.2 Batch Execution Flow
```
User → Create Batch → BatchesView
  → Save to config/batches.json
  → (Optional) Schedule via APScheduler
  → On Trigger → batch_runner.run_batch()
    → Loop: Execute each transaction
    → Collect: TransactionResult objects
    → Generate: Consolidated PDF
    → Send: Email with attachment
```

---

## 6. Deployment

### 6.1 Requirements
- Windows 10/11
- Python 3.10+
- SAP GUI 7.70+ with Scripting enabled
- Network access to SMTP server (for email)

### 6.2 Installation
```bash
pip install flet pandas reportlab pillow pywin32 apscheduler
```

### 6.3 Running
```bash
run_gui.bat
# or
python src/gui/app.py
```

---

## 7. Security Considerations

Current implementation note:
- SAP passwords are stored only in Windows Credential Manager through `keyring`.
- The packaged runtime does not persist SAP passwords in `profiles.json`.

| Risk | Mitigation |
|------|------------|
| SAP Credentials | Stored only in Windows Credential Manager through keyring |
| SMTP Password | Stored in settings.json (should use env vars in production) |
| SAP Scripting | Requires admin-enabled SAP GUI settings |

---

## 8. Future Enhancements

1. **Database Backend** - Replace JSON with SQLite/PostgreSQL
2. **Web Interface** - Optional browser-based access
3. **More Transactions** - Add SM58, SE16, etc.
4. **OAuth/SSO** - Integrate with Azure AD for authentication
5. **Docker Container** - Containerized deployment
