# SAP Automation Framework - Low-Level Design (LLD)

> Historical note: this document still includes pre-hardening examples such as persisted passwords and repo-local paths. Treat it as background only until fully refreshed. The current source of truth is [Security and Data Handling](SECURITY_AND_DATA_HANDLING.md) and [Release Process](RELEASE_PROCESS.md).

## 1. Introduction

This document provides detailed design specifications for each component, including class diagrams, data structures, and API definitions.

---

## 2. Data Structures

### 2.1 Configuration Data

#### Profile (src/config/profiles.py)
```python
@dataclass
class Profile:
    name: str           # Unique identifier, e.g., "DEV_JSMITH"
    system: str         # SAP Logon connection id/name, e.g., "HP1 Test Server"
    sid: str            # SAP system ID metadata, e.g., "HP1"
    client: str         # SAP Client, e.g., "100"
    user: str           # SAP Username
    language: str       # SAP logon language, e.g., "EN"
    auth_mode: str      # manual, stored_credential, or sso
    credential_ref: str # Windows Credential Manager lookup key
```

**Storage**: `%LOCALAPPDATA%\SAP Automation\config\profiles.json`
```json
{
  "profiles": [
    {
      "name": "DEV_JSMITH",
      "system": "HP1 Test Server",
      "sid": "HP1",
      "client": "100",
      "user": "JSMITH",
      "language": "EN",
      "auth_mode": "stored_credential",
      "credential_ref": "dev_jsmith"
    }
  ]
}
```

#### Settings (src/config/settings.py)
```python
@dataclass
class Settings:
    smtp_server: str = ""
    smtp_port: str = "587"
    smtp_user: str = ""
    smtp_password: str = ""
    email_to: str = ""
    auto_screenshot: bool = True
    auto_pdf: bool = False
    auto_email: bool = False
```

**Storage**: `config/settings.json`

#### Batch (src/config/batches.py)
```python
@dataclass
class Batch:
    name: str                    # "Morning Health Check"
    transactions: List[str]      # ["SM50", "SM21", "ST22"]
    recipients: List[str]        # ["admin@company.com"]
    schedule: Optional[str]      # "08:00" or None
    enabled: bool = True
```

**Storage**: `config/batches.json`
```json
{
  "batches": [
    {
      "name": "Morning Health Check",
      "transactions": ["SM50", "SM21"],
      "recipients": ["admin@company.com"],
      "schedule": "08:00",
      "enabled": true
    }
  ]
}
```

---

### 2.2 Runtime Data

#### AppState (src/gui/state.py)
```python
@dataclass
class AppState:
    # SAP Connection
    session: Any = None              # win32com SAP session object
    sap_connected: bool = False
    current_user: str = ""
    
    # Configuration
    profiles: List[dict] = field(default_factory=list)
    sap_connections: List[dict] = field(default_factory=list)
    settings: dict = field(default_factory=dict)
    history: List[dict] = field(default_factory=list)
    
    # UI References
    status_text: ft.Text = None
    progress_bar: ft.ProgressBar = None
    _app_page: ft.Page = None
    
    # Callbacks
    _on_connect_callbacks: List[Callable] = field(default_factory=list)
    _on_history_update_callbacks: List[Callable] = field(default_factory=list)
```

#### TransactionResult (src/services/batch_runner.py)
```python
@dataclass
class TransactionResult:
    tcode: str                       # "SM50"
    status: str                      # "success" | "error"
    data: Optional[pd.DataFrame]     # Extracted table data
    screenshot_path: Optional[Path]  # Path to screenshot
    excel_path: Optional[Path]       # Path to Excel export
    error: Optional[str]             # Error message if failed
    duration_seconds: float = 0
```

#### BatchResult (src/services/batch_runner.py)
```python
@dataclass
class BatchResult:
    batch_name: str
    start_time: datetime
    end_time: Optional[datetime]
    status: str                      # "running" | "success" | "partial" | "failed"
    transaction_results: List[TransactionResult]
    pdf_path: Optional[Path]
    error: Optional[str]
    
    @property
    def success_count(self) -> int
    
    @property
    def error_count(self) -> int
```

---

## 3. Class Diagrams

### 3.1 View Classes

```
                    ft.Container
                         │
       ┌─────────────────┼─────────────────┐
       │                 │                 │
ConnectionView   TransactionView    BatchesView
       │                 │                 │
  _build()          _build()          _build()
  _on_connect()     _on_run()         _on_save_batch()
  _load_profile()   _add_history()    _on_run_batch()
```

### 3.2 Service Classes

```
┌─────────────────────────────────────────────────────────────┐
│                    batch_runner.py                          │
├─────────────────────────────────────────────────────────────┤
│ run_batch(batch_name, session, on_progress) -> BatchResult  │
│ _run_single_transaction(tcode, session) -> TransactionResult│
└─────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────┐
│                      scheduler.py                           │
├─────────────────────────────────────────────────────────────┤
│ scheduler: BackgroundScheduler                              │
│ start_scheduler() -> None                                   │
│ stop_scheduler() -> None                                    │
│ reload_schedules() -> None                                  │
│ schedule_batch(batch_name, schedule) -> bool                │
│ unschedule_batch(batch_name) -> None                        │
│ get_next_run_time(batch_name) -> str                        │
│ _run_scheduled_batch(batch_name) -> BatchResult             │
└─────────────────────────────────────────────────────────────┘
```

---

## 4. API Specifications

### 4.1 SAP Utils (src/core/sap_utils.py)

```python
def get_sap_connections() -> List[dict]:
    """
    Read SAP Logon connections from SAPUILandscape XML files.
    
    Returns:
        List of dicts with keys: id, name, sid, server, uuid
    """
```

### 4.2 Screenshot (src/core/screenshot.py)

```python
def capture_sap_window(prefix: str = "SAP") -> Optional[Path]:
    """
    Capture screenshot of the SAP GUI window.
    
    Args:
        prefix: Filename prefix
    
    Returns:
        Path to saved screenshot or None if failed
    """
```

### 4.3 Excel Export (src/export/excel.py)

```python
def export_to_excel(
    df: pd.DataFrame,
    output_dir: Path,
    prefix: str = "export"
) -> Path:
    """
    Export DataFrame to Excel file.
    
    Args:
        df: Data to export
        output_dir: Directory for output file
        prefix: Filename prefix
    
    Returns:
        Path to created Excel file
    """
```

### 4.4 PDF Export (src/export/pdf.py)

```python
def create_report(
    title: str,
    data: Union[pd.DataFrame, list, dict],
    output_path: Optional[Path] = None,
    prefix: str = "report",
    screenshot_path: Optional[Path] = None
) -> Path:
    """
    Create single-transaction PDF report.
    """

def create_batch_report(batch_result: BatchResult) -> Path:
    """
    Create consolidated PDF report for a batch.
    
    Includes:
    - Cover page with summary
    - Per-transaction: header, data table, screenshot
    """
```

### 4.5 Email (src/export/email.py)

```python
def send_email(
    subject: str,
    body: str,
    to: str,
    smtp_server: str,
    smtp_port: int,
    smtp_user: str,
    smtp_password: str,
    attachments: Optional[List[Path]] = None
) -> bool:
    """
    Send email with optional attachments.
    """

def send_batch_report(
    batch_name: str,
    recipients: List[str],
    batch_result: BatchResult,
    pdf_path: Optional[Path] = None
) -> bool:
    """
    Send batch report email to multiple recipients.
    """

def send_failure_alert(
    batch_name: str,
    recipients: List[str],
    error: str
) -> bool:
    """
    Send failure alert when scheduled batch fails.
    """
```

---

## 5. Sequence Diagrams

### 5.1 Batch Execution

```
User          BatchesView      batch_runner      Transactions       PDF/Email
  │               │                 │                  │                │
  │─── Run ──────>│                 │                  │                │
  │               │── run_batch ───>│                  │                │
  │               │                 │                  │                │
  │               │                 │── for each tcode ─>│              │
  │               │                 │<── TransactionResult │            │
  │               │                 │                  │                │
  │               │                 │── create_batch_report ────────────>│
  │               │                 │<── pdf_path ──────────────────────│
  │               │                 │                  │                │
  │               │                 │── send_batch_report ──────────────>│
  │               │<─ BatchResult ──│                  │                │
```

### 5.2 Scheduled Batch

```
APScheduler            scheduler.py           batch_runner
    │                       │                      │
    │── trigger job ───────>│                      │
    │                       │── _run_scheduled_batch │
    │                       │          │           │
    │                       │          │── get SAP session
    │                       │          │           │
    │                       │          │── run_batch ──────>│
    │                       │          │<── BatchResult ────│
    │                       │          │           │
    │                       │<─────────│           │
    │                       │                      │
    │                       │── (if error) send_failure_alert
```

---

## 6. Error Codes and Messages

| Code | Message | Recovery |
|------|---------|----------|
| E001 | "No SAP session available" | Connect to SAP first |
| E002 | "Could not find SM50 table" | Check SAP screen state |
| E003 | "SAP connection failed" | Check SAP Logon entry and client network/DNS |
| E004 | "Timeout waiting for SAP login" | Check credentials |
| E005 | "Email not configured" | Fill SMTP settings |
| E006 | "Batch not found" | Create batch first |

---

## 7. File System Layout

```
SAP_Automation/
├── run_gui.bat                  # Entry point
├── requirements.txt             # Python dependencies
├── config/                      # Configuration files
│   ├── profiles.json            # SAP connection profiles
│   ├── settings.json            # Application settings
│   ├── batches.json             # Batch definitions
│   └── execution_history.json   # Execution log
├── reports/                     # Generated reports
│   ├── excel/                   # Excel exports
│   ├── pdf/                     # PDF reports
│   └── screenshots/             # SAP screenshots
├── logs/                        # Application logs
│   └── sap_automation_*.log
├── docs/                        # Documentation
│   ├── ARCHITECTURE.md
│   ├── HIGH_LEVEL_DESIGN.md
│   └── LOW_LEVEL_DESIGN.md
└── src/                         # Source code
    ├── config/                  # Configuration module
    ├── core/                    # Core utilities
    ├── export/                  # Export functionality
    ├── gui/                     # User interface
    │   ├── views/               # View components
    │   └── components/          # Reusable components
    ├── services/                # Background services
    ├── transactions/            # Transaction implementations
    └── utils/                   # Shared utilities
```

---

## 8. Testing Strategy

### 8.1 Unit Tests
- Configuration loading/saving
- Data transformations
- PDF generation (mock data)

### 8.2 Integration Tests
- SAP connection (requires SAP)
- Email sending (requires SMTP)
- Scheduler execution

### 8.3 Manual Tests
- Full batch workflow
- Scheduled execution
- Cross-transaction batches
