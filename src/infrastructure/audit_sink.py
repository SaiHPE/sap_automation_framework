"""Audit sink adapter over the existing Windows Event Log helpers."""

from contextlib import AbstractContextManager
from typing import Any

from src.domain.models import HealthStatus, Settings
from src.utils.audit import audit_event, audit_scope, initialize_audit


class WindowsAuditSink:
    """Thin adapter over the existing structured audit helpers."""

    def initialize(self, settings: Settings) -> HealthStatus:
        status = initialize_audit(settings)
        return HealthStatus(available=status.available, source=status.source, reason=status.reason)

    def record(self, action: str, result: str, **payload: Any) -> None:
        audit_event(action, result, **payload)

    def scope(self, **payload: Any) -> AbstractContextManager[dict[str, Any]]:
        return audit_scope(**payload)
