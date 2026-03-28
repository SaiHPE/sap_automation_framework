"""Application assembly helpers."""

from src.application.facade import ApplicationFacade
from src.application.runtime import RuntimeSession
from src.application.services import (
    BatchService,
    OperationsService,
    ProfileService,
    TransactionService,
    WorkspaceService,
)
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
    runtime_session = RuntimeSession()
    profile_repository = JsonProfileRepository()
    batch_repository = JsonBatchRepository()
    settings_repository = JsonSettingsRepository()
    history_repository = JsonHistoryRepository()
    credential_store = CredentialManagerStore()
    sap_gateway = SapGuiGateway()
    file_gateway = ManagedFileGateway()
    scheduler_gateway = BackgroundSchedulerGateway()
    audit_sink = WindowsAuditSink()

    return ApplicationFacade(
        workspace_service=WorkspaceService(
            profile_repository=profile_repository,
            batch_repository=batch_repository,
            settings_repository=settings_repository,
            history_repository=history_repository,
            credential_store=credential_store,
            sap_gateway=sap_gateway,
            file_gateway=file_gateway,
            audit_sink=audit_sink,
            runtime_session=runtime_session,
        ),
        profile_service=ProfileService(
            profile_repository=profile_repository,
            batch_repository=batch_repository,
            credential_store=credential_store,
            sap_gateway=sap_gateway,
            audit_sink=audit_sink,
            runtime_session=runtime_session,
        ),
        transaction_service=TransactionService(
            profile_repository=profile_repository,
            history_repository=history_repository,
            sap_gateway=sap_gateway,
            runtime_session=runtime_session,
        ),
        batch_service=BatchService(
            profile_repository=profile_repository,
            batch_repository=batch_repository,
            history_repository=history_repository,
            sap_gateway=sap_gateway,
            scheduler_gateway=scheduler_gateway,
            audit_sink=audit_sink,
            runtime_session=runtime_session,
        ),
        operations_service=OperationsService(
            settings_repository=settings_repository,
            history_repository=history_repository,
            file_gateway=file_gateway,
            audit_sink=audit_sink,
        ),
    )
