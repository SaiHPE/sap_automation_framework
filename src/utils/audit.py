"""
Audit and Windows Event Log helpers.
"""

import getpass
import json
import logging
import os
from collections.abc import Iterator
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from typing import TYPE_CHECKING, Any
from uuid import uuid4

_win32api: Any
_win32con: Any
_win32evtlog: Any
_win32evtlogutil: Any
_win32security: Any

try:
    import win32api as _win32api
    import win32con as _win32con
    import win32evtlog as _win32evtlog
    import win32evtlogutil as _win32evtlogutil
    import win32security as _win32security
except Exception:  # pragma: no cover - only triggered when pywin32 is unavailable
    _win32api = None
    _win32con = None
    _win32evtlog = None
    _win32evtlogutil = None
    _win32security = None

win32api: Any = _win32api
win32con: Any = _win32con
win32evtlog: Any = _win32evtlog
win32evtlogutil: Any = _win32evtlogutil
win32security: Any = _win32security

if TYPE_CHECKING:
    from src.domain.models import Settings

logger = logging.getLogger(__name__)

EVENT_SOURCE = "SAP Automation"
EVENT_ID = 1000


@dataclass
class AuditStatus:
    """Health status for Windows Event Log integration."""

    available: bool
    source: str = EVENT_SOURCE
    reason: str = ""


@dataclass(frozen=True)
class OperatorIdentity:
    """Windows operator identity for audit trails."""

    user: str = ""
    sid: Any = None


@dataclass
class AuditContext:
    """Scoped audit context inherited by nested actions."""

    sap_user: str = ""
    system_name: str = ""
    system_sid: str = ""
    system_host: str = ""
    connection_id: str = ""
    audit_session_id: str = ""
    operation_id: str = ""
    transaction_code: str = ""
    batch_name: str = ""
    trigger_mode: str = ""

    def to_payload(self) -> dict[str, Any]:
        """Return a clean payload fragment."""
        return _clean_fields(asdict(self))


_audit_status = AuditStatus(False, EVENT_SOURCE, "Not initialized")
_audit_context_var: ContextVar[dict[str, Any] | None] = ContextVar("audit_context", default=None)
_operator_identity_cache: OperatorIdentity | None = None


def create_audit_session_id() -> str:
    """Create a correlation ID for a connected SAP session."""
    return str(uuid4())


def create_operation_id() -> str:
    """Create a correlation ID for a single transaction or batch run."""
    return str(uuid4())


def build_audit_context(
    *,
    connection: dict | None = None,
    sap_user: str = "",
    audit_session_id: str = "",
    operation_id: str = "",
    transaction_code: str = "",
    batch_name: str = "",
    trigger_mode: str = "",
) -> AuditContext:
    """Build a normalized audit context from known SAP state."""
    connection = connection or {}
    return AuditContext(
        sap_user=(sap_user or "").strip(),
        system_name=(connection.get("name", "") or "").strip(),
        system_sid=(connection.get("sid", "") or "").strip(),
        system_host=(connection.get("server", "") or "").strip(),
        connection_id=(connection.get("uuid") or connection.get("id") or "").strip(),
        audit_session_id=(audit_session_id or "").strip(),
        operation_id=(operation_id or "").strip(),
        transaction_code=(transaction_code or "").strip(),
        batch_name=(batch_name or "").strip(),
        trigger_mode=(trigger_mode or "").strip(),
    )


def get_current_audit_context() -> dict[str, Any]:
    """Return the currently active audit context."""
    return dict(_audit_context_var.get() or {})


@contextmanager
def audit_scope(context: AuditContext | None = None, **overrides: Any) -> Iterator[dict[str, Any]]:
    """Apply audit context to nested audit events in the current thread."""
    current = get_current_audit_context()
    merged = dict(current)
    if context:
        merged.update(context.to_payload())
    merged.update(_clean_fields(overrides))
    token = _audit_context_var.set(merged)
    try:
        yield merged
    finally:
        _audit_context_var.reset(token)


def initialize_audit(settings: "Settings") -> AuditStatus:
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

        operator = _resolve_operator_identity()
        payload = _base_payload("audit_init", "success", operator.user)
        _write_windows_event(payload, "success", operator.sid)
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
    if result in {"failure", "failed", "error", "denied"} and win32evtlog:
        return win32evtlog.EVENTLOG_ERROR_TYPE
    if result in {"warning", "partial"} and win32evtlog:
        return win32evtlog.EVENTLOG_WARNING_TYPE
    return win32evtlog.EVENTLOG_INFORMATION_TYPE if win32evtlog else 0


def _clean_fields(fields: dict[str, Any]) -> dict[str, Any]:
    """Drop empty values so payloads stay compact and readable."""
    cleaned: dict[str, Any] = {}
    for key, value in fields.items():
        if value is None:
            continue
        if isinstance(value, str):
            value = value.strip()
            if not value:
                continue
        elif isinstance(value, (list, tuple, set, dict)) and not value:
            continue
        cleaned[key] = value
    return cleaned


def _resolve_operator_identity() -> OperatorIdentity:
    """Resolve the Windows account running the process."""
    global _operator_identity_cache

    if _operator_identity_cache is not None:
        return _operator_identity_cache

    operator_user = ""
    operator_sid = None

    if win32api and win32con and win32security:
        try:
            token = win32security.OpenProcessToken(
                win32api.GetCurrentProcess(), win32con.TOKEN_QUERY
            )
            operator_sid = win32security.GetTokenInformation(token, win32security.TokenUser)[0]
            operator_user = win32api.GetUserNameEx(win32con.NameSamCompatible)
        except Exception:
            logger.debug(
                "Failed to resolve Windows operator identity via token lookup", exc_info=True
            )

    if not operator_user:
        domain = (os.environ.get("USERDOMAIN") or "").strip()
        username = (os.environ.get("USERNAME") or getpass.getuser() or "").strip()
        operator_user = (
            f"{domain}\\{username}" if domain and username and "\\" not in username else username
        )

    _operator_identity_cache = OperatorIdentity(user=operator_user, sid=operator_sid)
    return _operator_identity_cache


def _base_payload(action: str, result: str, operator_user: str) -> dict[str, Any]:
    """Build the universal audit payload fields."""
    return {
        "timestamp": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "action": action,
        "result": result,
        "operator_user": operator_user,
    }


def _write_windows_event(payload: dict[str, Any], result: str, sid: Any = None) -> None:
    """Write a payload to Windows Event Log."""
    if not win32evtlogutil:
        return

    win32evtlogutil.ReportEvent(
        EVENT_SOURCE,
        EVENT_ID,
        eventType=_event_type_for_result(result),
        strings=[json.dumps(payload, sort_keys=True)],
        sid=sid,
    )


def audit_event(
    action: str,
    result: str,
    *,
    sap_user: str = "",
    system_name: str = "",
    system_sid: str = "",
    system_host: str = "",
    connection_id: str = "",
    audit_session_id: str = "",
    operation_id: str = "",
    transaction_code: str = "",
    batch_name: str = "",
    artifact_type: str = "",
    file_path: str | None = None,
    trigger_mode: str = "",
    details: dict | None = None,
) -> None:
    """Emit a structured audit event to Windows Event Log when available."""
    operator = _resolve_operator_identity()
    payload = _base_payload(action, result, operator.user)

    payload.update(get_current_audit_context())
    payload.update(
        _clean_fields(
            {
                "sap_user": sap_user,
                "system_name": system_name,
                "system_sid": system_sid,
                "system_host": system_host,
                "connection_id": connection_id,
                "audit_session_id": audit_session_id,
                "operation_id": operation_id,
                "transaction_code": transaction_code,
                "batch_name": batch_name,
                "artifact_type": artifact_type,
                "file_path": file_path,
                "trigger_mode": trigger_mode,
                "details": details,
            }
        )
    )

    logger.info("AUDIT %s", json.dumps(payload, sort_keys=True))

    if not _audit_status.available or not win32evtlogutil:
        return

    try:
        _write_windows_event(payload, result, operator.sid)
    except Exception:
        logger.debug("Failed to write Windows Event Log audit event", exc_info=True)
