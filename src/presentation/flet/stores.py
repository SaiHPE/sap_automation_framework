"""Observable Flet view-model stores."""

from dataclasses import dataclass, field

import flet as ft

from src.domain.models import (
    Batch,
    BatchDraft,
    CredentialStatus,
    ExecutionContext,
    FileCategory,
    FileRecord,
    HealthStatus,
    HistoryEntry,
    OperationState,
    Profile,
    ProfileDraft,
)
from src.utils.constants import APP_DATA_ROOT


@ft.observable
@dataclass
class ShellStore:
    status_message: str = "Ready."
    status_tone: str = "neutral"


@ft.observable
@dataclass
class ConnectionStore:
    profiles: list[Profile] = field(default_factory=list)
    sap_connections: list[dict] = field(default_factory=list)
    selected_profile_id: str = ""
    draft: ProfileDraft = field(default_factory=ProfileDraft.empty)
    dirty: bool = False
    prompt_password: str = ""
    stored_password_input: str = ""
    credential_status: CredentialStatus = field(
        default_factory=lambda: CredentialStatus(
            available=False,
            has_password=False,
            message="Stored passwords unavailable until the keyring health check completes.",
        )
    )
    keyring_status: HealthStatus = field(default_factory=lambda: HealthStatus(False, "", ""))
    audit_status: HealthStatus = field(default_factory=lambda: HealthStatus(False, "", ""))
    execution_context: ExecutionContext = field(default_factory=ExecutionContext.disconnected)
    operation: OperationState = field(default_factory=OperationState.idle)


@ft.observable
@dataclass
class TransactionStore:
    selected_transaction: str = "SM50"
    capture_screenshot: bool = True
    generate_pdf: bool = False
    last_result: dict = field(default_factory=dict)
    operation: OperationState = field(default_factory=OperationState.idle)


@ft.observable
@dataclass
class BatchStore:
    batches: list[Batch] = field(default_factory=list)
    selected_batch_id: str = ""
    draft: BatchDraft = field(default_factory=BatchDraft.empty)
    dirty: bool = False
    schedule_input: str = ""
    next_run_by_batch_id: dict[str, str] = field(default_factory=dict)
    operation: OperationState = field(default_factory=OperationState.idle)


@ft.observable
@dataclass
class FilesStore:
    selected_category: FileCategory = "excel"
    items: list[FileRecord] = field(default_factory=list)
    current_folder: str = str(APP_DATA_ROOT)
    operation: OperationState = field(default_factory=OperationState.idle)


@ft.observable
@dataclass
class HistoryStore:
    entries: list[HistoryEntry] = field(default_factory=list)
    operation: OperationState = field(default_factory=OperationState.idle)


@ft.observable
@dataclass
class SettingsStore:
    storage_root: str = str(APP_DATA_ROOT)
    export_retention_text: str = "30"
    history_retention_text: str = "90"
    debug_log_retention_text: str = "30"
    windows_event_logging_enabled: bool = True
    keyring_status: HealthStatus = field(default_factory=lambda: HealthStatus(False, "", ""))
    audit_status: HealthStatus = field(default_factory=lambda: HealthStatus(False, "", ""))
    operation: OperationState = field(default_factory=OperationState.idle)
