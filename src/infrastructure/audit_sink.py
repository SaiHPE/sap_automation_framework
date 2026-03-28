"""Audit sink adapter over the existing Windows Event Log helpers."""

from src.domain.models import HealthStatus, Settings
from src.utils.audit import audit_event, initialize_audit


class WindowsAuditSink:
    """Thin adapter over the existing structured audit helpers."""

    def initialize(self, settings: Settings) -> HealthStatus:
        status = initialize_audit(settings)
        return HealthStatus(available=status.available, source=status.source, reason=status.reason)

    def record(self, action: str, result: str, **payload) -> None:
        audit_event(action, result, **payload)
