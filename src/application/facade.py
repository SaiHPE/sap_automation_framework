"""Presentation-facing application boundary over the service layer."""

from __future__ import annotations

from pathlib import Path

from src.application.ports import StatusCallback
from src.application.services import (
    BatchService,
    OperationsService,
    ProfileService,
    TransactionService,
    WorkspaceService,
)
from src.domain.models import (
    Batch,
    BatchDraft,
    BatchRunResult,
    CredentialStatus,
    ExecutionContext,
    FileCategory,
    FileRecord,
    HealthStatus,
    HistoryEntry,
    Profile,
    ProfileDraft,
    RunRequest,
    Settings,
    TransactionRunResult,
    WorkspaceSnapshot,
)


class ApplicationFacade:
    """Application boundary consumed by the presentation layer."""

    def __init__(
        self,
        *,
        workspace_service: WorkspaceService,
        profile_service: ProfileService,
        transaction_service: TransactionService,
        batch_service: BatchService,
        operations_service: OperationsService,
    ) -> None:
        self._workspace = workspace_service
        self._profile = profile_service
        self._transaction = transaction_service
        self._batch = batch_service
        self._operations = operations_service

    def bootstrap(self) -> WorkspaceSnapshot:
        return self._workspace.bootstrap(self._batch.next_run_by_batch_id())

    def start_scheduler(self) -> None:
        self._batch.start_scheduler(self._operations.run_scheduled_cleanup)

    def reload_schedules(self) -> None:
        self._batch.reload_schedules()

    def list_files(self, category: FileCategory, limit: int = 20) -> list[FileRecord]:
        return self._workspace.list_files(category, limit=limit)

    def open_file(self, path: Path) -> None:
        self._workspace.open_file(path)

    def open_folder(self, category: FileCategory) -> Path:
        return self._workspace.open_folder(category)

    def folder_for_category(self, category: FileCategory) -> Path:
        return self._workspace.folder_for_category(category)

    def delete_file(self, path: Path) -> bool:
        return self._workspace.delete_file(path)

    def list_history(self) -> list[HistoryEntry]:
        return self._workspace.list_history()

    def delete_history_entry(self, entry_id: str) -> bool:
        return self._workspace.delete_history_entry(entry_id)

    def save_profile(self, draft: ProfileDraft) -> Profile:
        return self._profile.save_profile(draft)

    def delete_profile(self, profile_id: str) -> bool:
        deleted = self._profile.delete_profile(profile_id)
        if deleted:
            self.reload_schedules()
        return deleted

    def credential_status(self, profile_id: str) -> CredentialStatus:
        return self._profile.credential_status(profile_id)

    def set_profile_password(self, profile_id: str, password: str) -> None:
        self._profile.set_profile_password(profile_id, password)

    def delete_profile_password(self, profile_id: str) -> bool:
        return self._profile.delete_profile_password(profile_id)

    def connect_profile(
        self,
        profile_id: str,
        *,
        prompt_password: str = "",
        status_callback: StatusCallback | None = None,
    ) -> ExecutionContext:
        return self._profile.connect_profile(
            profile_id,
            prompt_password=prompt_password,
            status_callback=status_callback,
        )

    def disconnect(self) -> ExecutionContext:
        return self._profile.disconnect()

    def save_batch(self, draft: BatchDraft) -> Batch:
        return self._batch.save_batch(draft)

    def delete_batch(self, batch_id: str) -> bool:
        return self._batch.delete_batch(batch_id)

    def get_next_run_time(self, batch_id: str) -> str:
        return self._batch.get_next_run_time(batch_id)

    def run_transaction(
        self,
        request: RunRequest,
        *,
        status_callback: StatusCallback | None = None,
    ) -> TransactionRunResult:
        return self._transaction.run_transaction(request, status_callback=status_callback)

    def run_batch_now(
        self,
        batch_id: str,
        *,
        status_callback: StatusCallback | None = None,
    ) -> BatchRunResult:
        return self._batch.run_batch_now(batch_id, status_callback=status_callback)

    def run_scheduled_batch(self, batch_id: str) -> BatchRunResult:
        return self._batch.run_scheduled_batch(batch_id)

    def save_settings(self, settings: Settings) -> HealthStatus:
        return self._operations.save_settings(settings)

    def run_cleanup(self, *, trigger_mode: str = "manual") -> dict[str, int]:
        return self._operations.run_cleanup(trigger_mode=trigger_mode)

    def run_scheduled_cleanup(self) -> None:
        self._operations.run_scheduled_cleanup()
