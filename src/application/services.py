"""Application services that own business workflows behind the facade."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import replace
from datetime import datetime
from pathlib import Path
from uuid import uuid4

from src.application.ports import (
    AuditSink,
    BatchRepository,
    CredentialStore,
    FileGateway,
    HistoryRepository,
    ProfileRepository,
    SapGateway,
    SchedulerGateway,
    SettingsRepository,
    StatusCallback,
)
from src.application.runtime import RuntimeSession
from src.domain.models import (
    LOGIN_STRATEGY_EXISTING_SESSION,
    LOGIN_STRATEGY_PROMPT_PASSWORD,
    LOGIN_STRATEGY_STORED_PASSWORD,
    Batch,
    BatchDraft,
    BatchRunResult,
    BatchTransactionResult,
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
from src.domain.transactions import SUPPORTED_TRANSACTION_CODES
from src.export.pdf import create_batch_report
from src.utils.constants import EXPORTS_DIR, LOGS_DIR


def _history_status(result_status: str) -> str:
    return "Success" if result_status == "success" else "Error"


def _build_history_entry(
    *,
    transaction_code: str,
    result: TransactionRunResult,
    batch_name: str,
) -> HistoryEntry:
    return HistoryEntry(
        id=str(uuid4()),
        timestamp=datetime.now().isoformat(),
        transaction=transaction_code,
        status=_history_status(result.status),
        excel=str(result.excel_path) if result.excel_path else "",
        screenshot=str(result.screenshot_path) if result.screenshot_path else "",
        pdf=str(result.pdf_path) if result.pdf_path else "",
        error=result.error,
        batch=batch_name,
    )


def _require_profile(profile_repository: ProfileRepository, profile_id: str) -> Profile:
    profile = profile_repository.get_profile(profile_id)
    if not profile:
        raise RuntimeError("The selected profile no longer exists.")
    return profile


def _require_batch(batch_repository: BatchRepository, batch_id: str) -> Batch:
    batch = batch_repository.get_batch(batch_id)
    if not batch:
        raise RuntimeError("The selected batch no longer exists.")
    return batch


def _compact_payload(**payload: object) -> dict[str, object]:
    compact: dict[str, object] = {}
    for key, value in payload.items():
        if value is None:
            continue
        if isinstance(value, str):
            value = value.strip()
            if not value:
                continue
        elif isinstance(value, (list, tuple, set, dict)) and not value:
            continue
        compact[key] = value
    return compact


def _profile_audit_payload(
    profile: Profile,
    *,
    sap_user: str | None = None,
    audit_session_id: str = "",
    operation_id: str = "",
    batch_name: str = "",
    trigger_mode: str = "",
) -> dict[str, object]:
    return _compact_payload(
        sap_user=profile.username if sap_user is None else sap_user,
        system_name=profile.connection_name,
        system_sid=profile.sid,
        system_host=profile.server,
        connection_id=profile.connection_id,
        audit_session_id=audit_session_id,
        operation_id=operation_id,
        batch_name=batch_name,
        trigger_mode=trigger_mode,
    )


def _execution_audit_payload(
    execution: ExecutionContext,
    *,
    fallback_profile: Profile | None = None,
    operation_id: str = "",
    batch_name: str = "",
    trigger_mode: str = "",
) -> dict[str, object]:
    connection = execution.active_connection
    fallback_connection_name = fallback_profile.connection_name if fallback_profile else ""
    fallback_sid = fallback_profile.sid if fallback_profile else ""
    fallback_host = fallback_profile.server if fallback_profile else ""
    fallback_connection_id = fallback_profile.connection_id if fallback_profile else ""
    fallback_user = fallback_profile.username if fallback_profile else ""
    return _compact_payload(
        sap_user=execution.current_user or fallback_user,
        system_name=connection.name if connection else fallback_connection_name,
        system_sid=connection.sid if connection else fallback_sid,
        system_host=connection.server if connection else fallback_host,
        connection_id=connection.id if connection else fallback_connection_id,
        audit_session_id=execution.audit_session_id,
        operation_id=operation_id,
        batch_name=batch_name,
        trigger_mode=trigger_mode,
    )


def _audit_result_for_batch(status: str) -> str:
    return "failure" if status == "failed" else status


class WorkspaceService:
    """Workspace read models plus file and history management."""

    def __init__(
        self,
        *,
        profile_repository: ProfileRepository,
        batch_repository: BatchRepository,
        settings_repository: SettingsRepository,
        history_repository: HistoryRepository,
        credential_store: CredentialStore,
        sap_gateway: SapGateway,
        file_gateway: FileGateway,
        audit_sink: AuditSink,
        runtime_session: RuntimeSession,
    ) -> None:
        self._profiles = profile_repository
        self._batches = batch_repository
        self._settings = settings_repository
        self._history = history_repository
        self._credentials = credential_store
        self._sap = sap_gateway
        self._files = file_gateway
        self._audit = audit_sink
        self._runtime = runtime_session

    def bootstrap(self, next_run_by_batch_id: dict[str, str]) -> WorkspaceSnapshot:
        settings = self._settings.load()
        return WorkspaceSnapshot(
            profiles=tuple(self._profiles.list_profiles()),
            batches=tuple(self._batches.list_batches()),
            connections=tuple(self._sap.list_connections()),
            history=tuple(self._history.list_entries()),
            settings=settings,
            keyring_status=self._credentials.health(),
            audit_status=self._audit.initialize(settings),
            execution_context=self._runtime.execution_context,
            next_run_by_batch_id=next_run_by_batch_id,
        )

    def list_files(self, category: FileCategory, limit: int = 20) -> list[FileRecord]:
        return self._files.list_files(category, limit=limit)

    def open_file(self, path: Path) -> None:
        self._files.open_path(path)

    def open_folder(self, category: FileCategory) -> Path:
        folder = self._files.folder_for_category(category)
        self._files.open_path(folder)
        return folder

    def folder_for_category(self, category: FileCategory) -> Path:
        return self._files.folder_for_category(category)

    def delete_file(self, path: Path) -> bool:
        deleted = self._files.delete_file(path)
        if deleted:
            self._history.clear_artifact_references(path)
            self._audit.record("file_delete", "success", file_path=str(path))
        else:
            self._audit.record("file_delete", "failure", file_path=str(path))
        return deleted

    def list_history(self) -> list[HistoryEntry]:
        return self._history.list_entries()

    def delete_history_entry(self, entry_id: str) -> bool:
        deleted = self._history.delete_entry(entry_id)
        self._audit.record(
            "history_delete",
            "success" if deleted else "failure",
            details={"history_entry_id": entry_id},
        )
        return deleted


class ProfileService:
    """Profile persistence, credential flows, and SAP connection lifecycle."""

    def __init__(
        self,
        *,
        profile_repository: ProfileRepository,
        batch_repository: BatchRepository,
        credential_store: CredentialStore,
        sap_gateway: SapGateway,
        audit_sink: AuditSink,
        runtime_session: RuntimeSession,
    ) -> None:
        self._profiles = profile_repository
        self._batches = batch_repository
        self._credentials = credential_store
        self._sap = sap_gateway
        self._audit = audit_sink
        self._runtime = runtime_session

    def save_profile(self, draft: ProfileDraft) -> Profile:
        profile = draft.build()
        self._validate_profile(profile)
        self._profiles.save_profile(profile)
        self._audit.record(
            "profile_save",
            "success",
            details={"profile_id": profile.id, "profile_name": profile.name},
        )
        return profile

    def delete_profile(self, profile_id: str) -> bool:
        if not profile_id:
            return False

        deleted = self._profiles.delete_profile(profile_id)
        if deleted:
            self._credentials.delete_password(profile_id)
            if self._runtime.execution_context.active_profile_id == profile_id:
                self._runtime.clear()
            for batch in self._batches.list_batches():
                if batch.profile_id == profile_id:
                    self._batches.delete_batch(batch.id)

        self._audit.record(
            "profile_delete",
            "success" if deleted else "failure",
            details={"profile_id": profile_id},
        )
        return deleted

    def credential_status(self, profile_id: str) -> CredentialStatus:
        return self._credentials.status(profile_id)

    def set_profile_password(self, profile_id: str, password: str) -> None:
        if not profile_id:
            raise ValueError("Save the profile first before storing a password.")
        if not password:
            raise ValueError("Enter a password to store.")
        self._credentials.set_password(profile_id, password)
        self._audit.record("credential_store", "success", details={"profile_id": profile_id})

    def delete_profile_password(self, profile_id: str) -> bool:
        deleted = self._credentials.delete_password(profile_id)
        self._audit.record(
            "credential_delete",
            "success" if deleted else "failure",
            details={"profile_id": profile_id},
        )
        return deleted

    def connect_profile(
        self,
        profile_id: str,
        *,
        prompt_password: str = "",
        status_callback: StatusCallback | None = None,
    ) -> ExecutionContext:
        profile = _require_profile(self._profiles, profile_id)
        password = ""
        if profile.login_strategy == LOGIN_STRATEGY_STORED_PASSWORD:
            password = self._credentials.get_password(profile.id)
            if not password:
                raise ValueError(f"No stored password exists for profile '{profile.name}'.")
        elif profile.login_strategy == LOGIN_STRATEGY_PROMPT_PASSWORD:
            password = (prompt_password or "").strip()
            if not password:
                raise ValueError("Enter a password for this connection attempt.")
        elif profile.login_strategy != LOGIN_STRATEGY_EXISTING_SESSION:
            raise ValueError("Unsupported login strategy.")

        audit_session_id = str(uuid4())
        connect_payload = _profile_audit_payload(profile, audit_session_id=audit_session_id)
        self._runtime.clear()
        self._audit.record("sap_connect_start", "started", **connect_payload)
        result = self._sap.connect(
            profile,
            password=password,
            status_callback=status_callback,
            audit_session_id=audit_session_id,
        )
        if not result.success:
            self._audit.record(
                "sap_connect_end",
                "failure",
                **connect_payload,
                details={"message": result.message, "tone": result.tone},
            )
            raise RuntimeError(result.message)
        context = self._runtime.set_context(result.context)
        self._audit.record(
            "sap_connect_end",
            "success",
            **_execution_audit_payload(context, fallback_profile=profile),
        )
        return context

    def disconnect(self) -> ExecutionContext:
        execution = self._runtime.execution_context
        if execution.sap_connected:
            profile = (
                self._profiles.get_profile(execution.active_profile_id)
                if execution.active_profile_id
                else None
            )
            self._audit.record(
                "sap_disconnect",
                "success",
                **_execution_audit_payload(execution, fallback_profile=profile),
            )
        return self._runtime.clear()

    def _validate_profile(self, profile: Profile) -> None:
        if not profile.name:
            raise ValueError("Enter a profile name.")
        if not profile.connection_id:
            raise ValueError("Select an SAP system.")
        if not profile.username:
            raise ValueError("Username is required.")
        if profile.login_strategy not in {
            LOGIN_STRATEGY_EXISTING_SESSION,
            LOGIN_STRATEGY_PROMPT_PASSWORD,
            LOGIN_STRATEGY_STORED_PASSWORD,
        }:
            raise ValueError("Select a valid login strategy.")
        if (
            profile.login_strategy == LOGIN_STRATEGY_STORED_PASSWORD
            and not self._credentials.health().available
        ):
            reason = self._credentials.health().reason or "Keyring unavailable"
            raise ValueError(f"Stored passwords are unavailable: {reason}")


class TransactionService:
    """Single-transaction execution plus history recording."""

    def __init__(
        self,
        *,
        profile_repository: ProfileRepository,
        history_repository: HistoryRepository,
        sap_gateway: SapGateway,
        runtime_session: RuntimeSession,
    ) -> None:
        self._profiles = profile_repository
        self._history = history_repository
        self._sap = sap_gateway
        self._runtime = runtime_session

    def run_transaction(
        self,
        request: RunRequest,
        *,
        status_callback: StatusCallback | None = None,
    ) -> TransactionRunResult:
        execution = self._runtime.execution_context
        if not execution.sap_connected or not execution.active_profile_id:
            raise RuntimeError("Connect with a saved profile before running a transaction.")

        profile = _require_profile(self._profiles, execution.active_profile_id)
        operation_id = str(uuid4())
        result = self._sap.run_transaction(
            profile,
            request,
            audit_session_id=execution.audit_session_id,
            operation_id=operation_id,
            trigger_mode="manual",
            status_callback=status_callback,
        )
        self._history.add_entry(
            _build_history_entry(
                transaction_code=request.transaction_code,
                result=result,
                batch_name="",
            )
        )
        return result


class BatchService:
    """Batch persistence, scheduling, and execution."""

    def __init__(
        self,
        *,
        profile_repository: ProfileRepository,
        batch_repository: BatchRepository,
        history_repository: HistoryRepository,
        sap_gateway: SapGateway,
        scheduler_gateway: SchedulerGateway,
        audit_sink: AuditSink,
        runtime_session: RuntimeSession,
    ) -> None:
        self._profiles = profile_repository
        self._batches = batch_repository
        self._history = history_repository
        self._sap = sap_gateway
        self._scheduler = scheduler_gateway
        self._audit = audit_sink
        self._runtime = runtime_session
        self._scheduler_started = False

    def start_scheduler(self, cleanup_callback: Callable[[], None]) -> None:
        if self._scheduler_started:
            return
        self._scheduler.start()
        self._scheduler_started = True
        self.reload_schedules()
        self._scheduler.schedule_daily("retention_cleanup", 3, 0, cleanup_callback)

    def reload_schedules(self) -> None:
        self._scheduler.unschedule_prefix("batch_")
        for batch in self._batches.list_batches():
            if not batch.enabled:
                continue
            for index, time_str in enumerate(batch.schedule_times):
                if ":" not in time_str:
                    continue
                hour_text, minute_text = time_str.split(":", 1)
                job_id = f"batch_{batch.id}_{index}"
                self._scheduler.schedule_daily(
                    job_id,
                    int(hour_text),
                    int(minute_text),
                    self._scheduled_batch_callback(batch.id),
                )

    def save_batch(self, draft: BatchDraft) -> Batch:
        batch = draft.build()
        self._validate_batch(batch)
        self._batches.save_batch(batch)
        self.reload_schedules()
        self._audit.record(
            "batch_save",
            "success",
            batch_name=batch.name,
            details={"batch_id": batch.id},
        )
        return batch

    def delete_batch(self, batch_id: str) -> bool:
        deleted = self._batches.delete_batch(batch_id)
        if deleted:
            self._scheduler.unschedule_prefix(f"batch_{batch_id}_")
        self._audit.record(
            "batch_delete",
            "success" if deleted else "failure",
            details={"batch_id": batch_id},
        )
        return deleted

    def get_next_run_time(self, batch_id: str) -> str:
        return self._scheduler.next_run_for_prefix(f"batch_{batch_id}_")

    def next_run_by_batch_id(self) -> dict[str, str]:
        mapping: dict[str, str] = {}
        for batch in self._batches.list_batches():
            mapping[batch.id] = self.get_next_run_time(batch.id) if batch.enabled else "Manual"
        return mapping

    def run_batch_now(
        self,
        batch_id: str,
        *,
        status_callback: StatusCallback | None = None,
    ) -> BatchRunResult:
        batch = _require_batch(self._batches, batch_id)
        execution = self._runtime.execution_context
        if not execution.sap_connected or execution.active_profile_id != batch.profile_id:
            profile = _require_profile(self._profiles, batch.profile_id)
            raise RuntimeError(f"Connect with profile '{profile.name}' before running this batch.")
        return self._run_batch(batch, trigger_mode="manual", status_callback=status_callback)

    def run_scheduled_batch(self, batch_id: str) -> BatchRunResult:
        batch = _require_batch(self._batches, batch_id)
        return self._run_batch(batch, trigger_mode="scheduled", status_callback=None)

    def _run_batch(
        self,
        batch: Batch,
        *,
        trigger_mode: str,
        status_callback: StatusCallback | None,
    ) -> BatchRunResult:
        profile = _require_profile(self._profiles, batch.profile_id)
        execution = self._runtime.execution_context
        use_runtime_context = (
            trigger_mode == "manual"
            and execution.sap_connected
            and execution.active_profile_id == batch.profile_id
        )
        audit_session_id = execution.audit_session_id if use_runtime_context else str(uuid4())
        operation_id = str(uuid4())
        batch_scope_payload = (
            _execution_audit_payload(
                execution,
                fallback_profile=profile,
                operation_id=operation_id,
                batch_name=batch.name,
                trigger_mode=trigger_mode,
            )
            if use_runtime_context
            else _profile_audit_payload(
                profile,
                audit_session_id=audit_session_id,
                operation_id=operation_id,
                batch_name=batch.name,
                trigger_mode=trigger_mode,
            )
        )
        start_time = datetime.now()
        item_results: list[BatchTransactionResult] = []
        with self._audit.scope(**batch_scope_payload):
            self._audit.record("batch_start", "started")
            for index, transaction_code in enumerate(batch.transactions, start=1):
                if status_callback:
                    status_callback(
                        f"Running {transaction_code} ({index}/{len(batch.transactions)})...",
                        "info",
                    )

                result = self._sap.run_transaction(
                    profile,
                    RunRequest(
                        transaction_code=transaction_code,
                        capture_screenshot=True,
                        generate_pdf=False,
                    ),
                    audit_session_id=audit_session_id,
                    operation_id=operation_id,
                    batch_name=batch.name,
                    trigger_mode=trigger_mode,
                    status_callback=status_callback,
                )
                item_results.append(
                    BatchTransactionResult(
                        tcode=transaction_code,
                        status=result.status,
                        data=result.data,
                        screenshot_path=result.screenshot_path,
                        excel_path=result.excel_path,
                        error=result.error,
                        duration_seconds=result.duration_seconds,
                    )
                )
                self._history.add_entry(
                    _build_history_entry(
                        transaction_code=transaction_code,
                        result=replace(result, pdf_path=None),
                        batch_name=batch.name,
                    )
                )

            status = "success"
            if item_results and all(item.status == "error" for item in item_results):
                status = "failed"
            elif any(item.status == "error" for item in item_results):
                status = "partial"

            batch_result = BatchRunResult(
                batch_name=batch.name,
                start_time=start_time,
                end_time=datetime.now(),
                status=status,
                transaction_results=tuple(item_results),
            )
            pdf_path = None
            if item_results:
                try:
                    pdf_path = create_batch_report(batch_result)
                except Exception:
                    pdf_path = None
            batch_result = replace(batch_result, pdf_path=pdf_path)
            self._audit.record("batch_end", _audit_result_for_batch(status))
            return batch_result

    def _scheduled_batch_callback(self, batch_id: str) -> Callable[[], None]:
        def callback() -> None:
            self.run_scheduled_batch(batch_id)

        return callback

    def _validate_batch(self, batch: Batch) -> None:
        if not batch.name:
            raise ValueError("Enter a batch name.")
        if not batch.profile_id:
            raise ValueError("Select a profile for this batch.")
        if not batch.transactions:
            raise ValueError("Select at least one transaction.")
        for item in batch.transactions:
            if item not in SUPPORTED_TRANSACTION_CODES:
                raise ValueError(f"Unsupported transaction: {item}")
        if batch.enabled:
            for item in batch.schedule_times:
                if ":" not in item:
                    raise ValueError(f"Invalid schedule time: {item}")


class OperationsService:
    """Settings persistence plus retention cleanup routines."""

    def __init__(
        self,
        *,
        settings_repository: SettingsRepository,
        history_repository: HistoryRepository,
        file_gateway: FileGateway,
        audit_sink: AuditSink,
    ) -> None:
        self._settings = settings_repository
        self._history = history_repository
        self._files = file_gateway
        self._audit = audit_sink

    def save_settings(self, settings: Settings) -> HealthStatus:
        self._settings.save(settings)
        health = self._audit.initialize(settings)
        self._audit.record("settings_change", "success")
        return health

    def run_cleanup(self, *, trigger_mode: str = "manual") -> dict[str, int]:
        settings = self._settings.load()
        exports_removed = self._files.delete_files_older_than(
            EXPORTS_DIR, settings.export_retention_days
        )
        logs_removed = self._files.delete_files_older_than(
            LOGS_DIR, settings.debug_log_retention_days
        )
        history_removed = self._history.prune_older_than(settings.history_retention_days)
        summary = {
            "exports_removed": exports_removed,
            "logs_removed": logs_removed,
            "history_removed": history_removed,
        }
        self._audit.record(
            "retention_cleanup", "success", trigger_mode=trigger_mode, details=summary
        )
        return summary

    def run_scheduled_cleanup(self) -> None:
        self.run_cleanup(trigger_mode="scheduled")
