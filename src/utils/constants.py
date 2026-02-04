"""
Constants for SAP Automation Framework.
"""
from pathlib import Path

# Project root
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent

# Application metadata
APP_TITLE = "SAP Automation"
APP_VERSION = "3.0.0"

# Window dimensions
WINDOW_WIDTH = 1000
WINDOW_HEIGHT = 700

# Directories
CONFIG_DIR = PROJECT_ROOT / "config"
REPORTS_DIR = PROJECT_ROOT / "reports"
REPORTS_EXCEL_DIR = REPORTS_DIR / "excel"
REPORTS_PDF_DIR = REPORTS_DIR / "pdf"
REPORTS_SCREENSHOTS_DIR = REPORTS_DIR / "screenshots"

# Timeouts (seconds)
SAP_CONNECT_TIMEOUT = 30
SAP_TRANSACTION_TIMEOUT = 10

# Ensure directories exist
CONFIG_DIR.mkdir(exist_ok=True)
REPORTS_DIR.mkdir(exist_ok=True)
REPORTS_EXCEL_DIR.mkdir(exist_ok=True)
REPORTS_PDF_DIR.mkdir(exist_ok=True)
REPORTS_SCREENSHOTS_DIR.mkdir(exist_ok=True)
