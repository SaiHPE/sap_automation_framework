"""
Constants for SAP Automation Framework.
"""

import os
from pathlib import Path

# Project root
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent

# Managed application storage
LOCAL_APPDATA = Path(os.environ.get("LOCALAPPDATA", Path.home() / "AppData" / "Local"))
APP_DATA_ROOT = LOCAL_APPDATA / "SAP Automation"
CONFIG_DIR = APP_DATA_ROOT / "config"
EXPORTS_DIR = APP_DATA_ROOT / "exports"
EXPORTS_EXCEL_DIR = EXPORTS_DIR / "excel"
EXPORTS_PDF_DIR = EXPORTS_DIR / "pdf"
EXPORTS_SCREENSHOTS_DIR = EXPORTS_DIR / "screenshots"
LOGS_DIR = APP_DATA_ROOT / "logs"
TEMP_DIR = APP_DATA_ROOT / "temp"
SHORTCUTS_DIR = TEMP_DIR / "shortcuts"

# Application metadata
APP_TITLE = "SAP Automation"
APP_VERSION = "0.1.2"

# Window dimensions
WINDOW_WIDTH = 1000
WINDOW_HEIGHT = 700

# Timeouts (seconds)
SAP_CONNECT_TIMEOUT = 30
SAP_TRANSACTION_TIMEOUT = 10

# Ensure directories exist
APP_DATA_ROOT.mkdir(parents=True, exist_ok=True)
CONFIG_DIR.mkdir(parents=True, exist_ok=True)
EXPORTS_DIR.mkdir(parents=True, exist_ok=True)
EXPORTS_EXCEL_DIR.mkdir(parents=True, exist_ok=True)
EXPORTS_PDF_DIR.mkdir(parents=True, exist_ok=True)
EXPORTS_SCREENSHOTS_DIR.mkdir(parents=True, exist_ok=True)
LOGS_DIR.mkdir(parents=True, exist_ok=True)
TEMP_DIR.mkdir(parents=True, exist_ok=True)
SHORTCUTS_DIR.mkdir(parents=True, exist_ok=True)
