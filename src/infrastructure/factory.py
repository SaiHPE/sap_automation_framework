"""Application assembly helpers."""

from src.application.facade import ApplicationFacade
from src.infrastructure.audit_sink import WindowsAuditSink
from src.infrastructure.credential_store import CredentialManagerStore
from src.infrastructure.file_gateway import ManagedFileGateway
from src.infrastructure.repositories import (
    JsonBatchRepository,
    JsonHistoryRepository,
    JsonProfileRepository,
    JsonSettingsRepository,
)
from src.infrastructure.sap_gateway import SapGuiGateway
from src.infrastructure.scheduler_gateway import BackgroundSchedulerGateway


def create_application() -> ApplicationFacade:
    """Assemble the concrete application facade."""
    return ApplicationFacade(
        profile_repository=JsonProfileRepository(),
        batch_repository=JsonBatchRepository(),
        settings_repository=JsonSettingsRepository(),
        history_repository=JsonHistoryRepository(),
        credential_store=CredentialManagerStore(),
        sap_gateway=SapGuiGateway(),
        file_gateway=ManagedFileGateway(),
        scheduler_gateway=BackgroundSchedulerGateway(),
        audit_sink=WindowsAuditSink(),
    )
