"""
Audit and Windows Event Log helpers.
"""
from dataclasses import dataclass
from datetime import datetime
import json
import logging
from typing import Optional

try:
    import win32evtlog
    import win32evtlogutil
except Exception:  # pragma: no cover - only triggered when pywin32 is unavailable
    win32evtlog = None
    win32evtlogutil = None

from src.config.settings import Settings

logger = logging.getLogger(__name__)

EVENT_SOURCE = "SAP Automation"
EVENT_ID = 1000


@dataclass
class AuditStatus:
    """Health status for Windows Event Log integration."""

    available: bool
    source: str = EVENT_SOURCE
    reason: str = ""


_audit_status = AuditStatus(False, EVENT_SOURCE, "Not initialized")


def initialize_audit(settings: Settings) -> AuditStatus:
    """Initialize Windows Event Log audit integration."""
    global _audit_status

    if not settings.windows_event_logging_enabled:
        _audit_status = AuditStatus(False, EVENT_SOURCE, "Windows Event Log disabled in settings")
        return _audit_status

    if not win32evtlogutil or not win32evtlog:
        _audit_status = AuditStatus(False, EVENT_SOURCE, "pywin32 event log modules unavailable")
        return _audit_status

    try:
        try:
            win32evtlogutil.AddSourceToRegistry(EVENT_SOURCE, "Application")
        except Exception:
            logger.debug("Event source registration skipped", exc_info=True)

        win32evtlogutil.ReportEvent(
            EVENT_SOURCE,
            EVENT_ID,
            eventType=win32evtlog.EVENTLOG_INFORMATION_TYPE,
            strings=[json.dumps({
                "timestamp": datetime.utcnow().isoformat() + "Z",
                "action": "audit_init",
                "target": "windows_event_log",
                "result": "success",
            })],
        )
        _audit_status = AuditStatus(True, EVENT_SOURCE, "")
    except Exception as exc:
        logger.warning("Windows Event Log integration unavailable: %s", exc)
        _audit_status = AuditStatus(False, EVENT_SOURCE, str(exc))

    return _audit_status


def get_audit_status() -> AuditStatus:
    """Return the last-known audit status."""
    return _audit_status


def _event_type_for_result(result: str) -> int:
    """Map a result string to a Windows Event Log type."""
    result = (result or "").lower()
    if result in {"failure", "error", "denied"} and win32evtlog:
        return win32evtlog.EVENTLOG_ERROR_TYPE
    if result in {"warning", "partial"} and win32evtlog:
        return win32evtlog.EVENTLOG_WARNING_TYPE
    return win32evtlog.EVENTLOG_INFORMATION_TYPE if win32evtlog else 0


def audit_event(
    action: str,
    target: str,
    result: str,
    user: str = "",
    file_path: Optional[str] = None,
    details: Optional[dict] = None,
) -> None:
    """Emit a structured audit event to Windows Event Log when available."""
    payload = {
        "timestamp": datetime.utcnow().isoformat() + "Z",
        "user": user or "",
        "action": action,
        "target": target,
        "result": result,
    }
    if file_path:
        payload["file_path"] = file_path
    if details:
        payload["details"] = details

    logger.info(
        "AUDIT action=%s target=%s result=%s user=%s file_path=%s",
        action,
        target,
        result,
        user,
        file_path or "",
    )

    if not _audit_status.available or not win32evtlogutil:
        return

    try:
        win32evtlogutil.ReportEvent(
            EVENT_SOURCE,
            EVENT_ID,
            eventType=_event_type_for_result(result),
            strings=[json.dumps(payload, sort_keys=True)],
        )
    except Exception:
        logger.debug("Failed to write Windows Event Log audit event", exc_info=True)
