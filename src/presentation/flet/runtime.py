"""UI runtime that binds observable stores to application use cases."""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path
from typing import Any

import flet as ft

from src.application.facade import ApplicationFacade
from src.domain.models import (
    BatchDraft,
    CredentialStatus,
    FileCategory,
    FileRecord,
    HealthStatus,
    OperationState,
    ProfileDraft,
    RunRequest,
    Settings,
    WorkspaceSnapshot,
)
from src.presentation.flet.stores import (
    BatchStore,
    ConnectionStore,
    FilesStore,
    HistoryStore,
    SettingsStore,
    ShellStore,
    TransactionStore,
)
from src.utils.constants import APP_DATA_ROOT


class FletRuntime:
    """Presentation-layer command runtime and store synchronizer."""

    def __init__(self, page: ft.Page, app: ApplicationFacade):
        self.page = page
        self.app = app
        self.shell = ShellStore()
        self.connection = ConnectionStore()
        self.transaction = TransactionStore()
        self.batches = BatchStore()
        self.files = FilesStore()
        self.history = HistoryStore()
        self.settings = SettingsStore()

    def bootstrap(self) -> None:
        snapshot = self.app.bootstrap()
        self._apply_snapshot(snapshot)
        self.refresh_files()

    def _apply_snapshot(self, snapshot: WorkspaceSnapshot) -> None:
        self.connection.profiles = list(snapshot.profiles)
        self.connection.sap_connections = [
            {
                "id": item.id,
                "name": item.name,
                "sid": item.sid,
                "server": item.server,
                "uuid": item.uuid,
            }
            for item in snapshot.connections
        ]
        self.connection.keyring_status = snapshot.keyring_status
        self.connection.audit_status = snapshot.audit_status
        self.connection.execution_context = snapshot.execution_context
        self.history.entries = list(snapshot.history)
        self.batches.batches = list(snapshot.batches)
        self.batches.next_run_by_batch_id = dict(snapshot.next_run_by_batch_id)
        if snapshot.settings:
            self.settings.storage_root = snapshot.settings.storage_root
            self.settings.export_retention_text = str(snapshot.settings.export_retention_days)
            self.settings.history_retention_text = str(snapshot.settings.history_retention_days)
            self.settings.debug_log_retention_text = str(snapshot.settings.debug_log_retention_days)
            self.settings.windows_event_logging_enabled = (
                snapshot.settings.windows_event_logging_enabled
            )
        self.settings.keyring_status = snapshot.keyring_status
        self.settings.audit_status = snapshot.audit_status
        if self.connection.selected_profile_id and any(
            item.id == self.connection.selected_profile_id for item in self.connection.profiles
        ):
            self.select_profile(self.connection.selected_profile_id)
        elif self.connection.profiles:
            self.select_profile(self.connection.profiles[0].id)
        else:
            self.new_profile()
        if self.batches.selected_batch_id and any(
            item.id == self.batches.selected_batch_id for item in self.batches.batches
        ):
            self.select_batch(self.batches.selected_batch_id)
        else:
            self.new_batch()

    def set_shell_status(self, message: str, tone: str = "neutral") -> None:
        self.shell.status_message = message
        self.shell.status_tone = tone

    def refresh_reference_data(self) -> None:
        snapshot = self.app.bootstrap()
        self._apply_snapshot(snapshot)

    def new_profile(self) -> None:
        self.connection.selected_profile_id = ""
        self.connection.draft = ProfileDraft.empty()
        self.connection.dirty = False
        self.connection.prompt_password = ""
        self.connection.stored_password_input = ""
        self.connection.credential_status = CredentialStatus(
            available=self.connection.keyring_status.available,
            has_password=False,
            message=(
                "Save the profile first, then add a stored password "
                "if you want to use that strategy."
            )
            if self.connection.keyring_status.available
            else (
                "Stored passwords unavailable: "
                f"{self.connection.keyring_status.reason or 'Keyring unavailable'}"
            ),
        )
        self.connection.operation = OperationState.idle("Creating a new profile.")

    def select_profile(self, profile_id: str) -> None:
        profile = next((item for item in self.connection.profiles if item.id == profile_id), None)
        if not profile:
            self.new_profile()
            return
        self.connection.selected_profile_id = profile.id
        self.connection.draft = ProfileDraft.from_profile(profile)
        self.connection.dirty = False
        self.connection.prompt_password = ""
        self.connection.stored_password_input = ""
        self.connection.credential_status = self.app.credential_status(profile.id)
        self.connection.operation = OperationState.idle(f"Loaded profile '{profile.name}'.")

    def update_profile_field(self, field_name: str, value: Any) -> None:
        self.connection.draft = replace(self.connection.draft, **{field_name: value})
        self.connection.dirty = True
        if field_name == "login_strategy":
            self.connection.prompt_password = ""
            self.connection.stored_password_input = ""
        self.connection.credential_status = self.app.credential_status(self.connection.draft.id)

    def save_profile(self) -> None:
        self.connection.operation = OperationState.validating("Saving profile...")
        try:
            profile = self.app.save_profile(self.connection.draft)
            self.refresh_reference_data()
            self.select_profile(profile.id)
            self.connection.operation = OperationState.success(f"Profile '{profile.name}' saved.")
            self.set_shell_status(f"Profile '{profile.name}' saved.", "success")
        except Exception as exc:
            self.connection.operation = OperationState.error(str(exc))
            self.set_shell_status(str(exc), "error")

    def delete_profile(self) -> None:
        if not self.connection.selected_profile_id:
            return
        self.connection.operation = OperationState.validating("Deleting profile...")
        deleted = self.app.delete_profile(self.connection.selected_profile_id)
        self.refresh_reference_data()
        self.connection.operation = (
            OperationState.success("Profile deleted.")
            if deleted
            else OperationState.error("Profile could not be deleted.")
        )
        self.set_shell_status(self.connection.operation.message, "success" if deleted else "error")

    def set_stored_password(self) -> None:
        try:
            self.app.set_profile_password(
                self.connection.selected_profile_id or self.connection.draft.id,
                self.connection.stored_password_input,
            )
            self.connection.stored_password_input = ""
            self.connection.credential_status = self.app.credential_status(
                self.connection.selected_profile_id or self.connection.draft.id
            )
            self.connection.operation = OperationState.success("Stored password updated.")
            self.set_shell_status("Stored password updated.", "success")
        except Exception as exc:
            self.connection.operation = OperationState.error(str(exc))
            self.set_shell_status(str(exc), "error")

    def delete_stored_password(self) -> None:
        deleted = self.app.delete_profile_password(self.connection.selected_profile_id)
        self.connection.credential_status = self.app.credential_status(
            self.connection.selected_profile_id
        )
        self.connection.operation = (
            OperationState.success("Stored password deleted.")
            if deleted
            else OperationState.error("Stored password could not be deleted.")
        )
        self.set_shell_status(self.connection.operation.message, "success" if deleted else "error")

    def connect_profile(self) -> None:
        self.connection.operation = OperationState.running("Connecting to SAP...", is_blocking=True)
        self.set_shell_status("Connecting to SAP...", "info")
        self.page.run_thread(self._connect_worker)

    def _connect_worker(self) -> None:
        try:
            context = self.app.connect_profile(
                self.connection.selected_profile_id or self.connection.draft.id,
                prompt_password=self.connection.prompt_password,
                status_callback=self._connection_status_callback,
            )
            self.connection.execution_context = context
            self.connection.prompt_password = ""
            self.connection.operation = OperationState.success(
                f"Connected with profile '{context.active_profile_name}'."
            )
            self.set_shell_status(self.connection.operation.message, "success")
        except Exception as exc:
            self.connection.execution_context = self.app.bootstrap().execution_context
            self.connection.operation = OperationState.error(str(exc))
            self.set_shell_status(str(exc), "error")

    def disconnect(self) -> None:
        context = self.app.disconnect()
        self.connection.execution_context = context
        self.connection.operation = OperationState.success("Disconnected from SAP.")
        self.set_shell_status("Disconnected from SAP.", "success")

    def _connection_status_callback(self, message: str, tone: str) -> None:
        self.connection.operation = OperationState.running(message, is_blocking=True)
        self.set_shell_status(message, tone)

    def run_transaction(self) -> None:
        request = RunRequest(
            transaction_code=self.transaction.selected_transaction,
            capture_screenshot=self.transaction.capture_screenshot,
            generate_pdf=self.transaction.generate_pdf,
        )
        self.transaction.operation = OperationState.running(
            f"Running {request.transaction_code}...", is_blocking=True
        )
        self.set_shell_status(f"Running {request.transaction_code}...", "info")
        self.page.run_thread(self._run_transaction_worker, request)

    def _run_transaction_worker(self, request: RunRequest) -> None:
        try:
            result = self.app.run_transaction(
                request, status_callback=self._transaction_status_callback
            )
            self.transaction.last_result = {
                "transaction_code": result.transaction_code,
                "status": result.status,
                "excel_path": str(result.excel_path) if result.excel_path else "",
                "screenshot_path": str(result.screenshot_path) if result.screenshot_path else "",
                "pdf_path": str(result.pdf_path) if result.pdf_path else "",
                "error": result.error,
            }
            self.history.entries = self.app.list_history()
            self.refresh_files()
            if result.status == "success":
                self.transaction.operation = OperationState.success(
                    f"{result.transaction_code} completed successfully."
                )
                self.set_shell_status(self.transaction.operation.message, "success")
            else:
                self.transaction.operation = OperationState.error(
                    result.error or f"{result.transaction_code} failed."
                )
                self.set_shell_status(self.transaction.operation.message, "error")
        except Exception as exc:
            self.transaction.operation = OperationState.error(str(exc))
            self.set_shell_status(str(exc), "error")

    def _transaction_status_callback(self, message: str, tone: str) -> None:
        self.transaction.operation = OperationState.running(message, is_blocking=True)
        self.set_shell_status(message, tone)

    def new_batch(self) -> None:
        self.batches.selected_batch_id = ""
        self.batches.draft = BatchDraft.empty()
        if self.connection.profiles:
            self.batches.draft = replace(
                self.batches.draft, profile_id=self.connection.profiles[0].id
            )
        self.batches.dirty = False
        self.batches.schedule_input = ""
        self.batches.operation = OperationState.idle("Creating a new batch.")

    def select_batch(self, batch_id: str) -> None:
        batch = next((item for item in self.batches.batches if item.id == batch_id), None)
        if not batch:
            self.new_batch()
            return
        self.batches.selected_batch_id = batch.id
        self.batches.draft = BatchDraft.from_batch(batch)
        self.batches.dirty = False
        self.batches.schedule_input = ""
        self.batches.operation = OperationState.idle(f"Loaded batch '{batch.name}'.")

    def update_batch_field(self, field_name: str, value: Any) -> None:
        self.batches.draft = replace(self.batches.draft, **{field_name: value})
        self.batches.dirty = True

    def toggle_batch_transaction(self, transaction_code: str, selected: bool) -> None:
        current = set(self.batches.draft.transactions)
        if selected:
            current.add(transaction_code)
        else:
            current.discard(transaction_code)
        self.update_batch_field("transactions", tuple(sorted(current)))

    def add_schedule_time(self) -> None:
        value = (self.batches.schedule_input or "").strip()
        if not value:
            self.batches.operation = OperationState.error("Enter a schedule time in HH:MM format.")
            self.set_shell_status(self.batches.operation.message, "error")
            return
        schedule_times = set(self.batches.draft.schedule_times)
        schedule_times.add(value)
        self.batches.draft = replace(
            self.batches.draft, schedule_times=tuple(sorted(schedule_times))
        )
        self.batches.schedule_input = ""
        self.batches.dirty = True
        self.batches.operation = OperationState.success(f"Added schedule time {value}.")
        self.set_shell_status(self.batches.operation.message, "success")

    def remove_schedule_time(self, value: str) -> None:
        schedule_times = tuple(item for item in self.batches.draft.schedule_times if item != value)
        self.batches.draft = replace(self.batches.draft, schedule_times=schedule_times)
        self.batches.dirty = True
        self.batches.operation = OperationState.success(f"Removed schedule time {value}.")
        self.set_shell_status(self.batches.operation.message, "success")

    def save_batch(self) -> None:
        self.batches.operation = OperationState.validating("Saving batch...")
        try:
            batch = self.app.save_batch(self.batches.draft)
            self.refresh_reference_data()
            self.select_batch(batch.id)
            self.batches.operation = OperationState.success(f"Batch '{batch.name}' saved.")
            self.set_shell_status(self.batches.operation.message, "success")
        except Exception as exc:
            self.batches.operation = OperationState.error(str(exc))
            self.set_shell_status(str(exc), "error")

    def delete_batch(self) -> None:
        if not self.batches.selected_batch_id:
            return
        deleted = self.app.delete_batch(self.batches.selected_batch_id)
        self.refresh_reference_data()
        self.batches.operation = (
            OperationState.success("Batch deleted.")
            if deleted
            else OperationState.error("Batch could not be deleted.")
        )
        self.set_shell_status(self.batches.operation.message, "success" if deleted else "error")

    def run_batch(self) -> None:
        self.batches.operation = OperationState.running("Running batch...", is_blocking=True)
        self.set_shell_status("Running batch...", "info")
        self.page.run_thread(self._run_batch_worker)

    def _run_batch_worker(self) -> None:
        try:
            result = self.app.run_batch_now(
                self.batches.selected_batch_id,
                status_callback=self._batch_status_callback,
            )
            self.history.entries = self.app.list_history()
            self.refresh_files()
            if result.status == "success":
                self.batches.operation = OperationState.success("Batch completed successfully.")
                self.set_shell_status(self.batches.operation.message, "success")
            elif result.status == "partial":
                self.batches.operation = OperationState.error(
                    "Batch completed with some errors.", can_retry=True
                )
                self.set_shell_status(self.batches.operation.message, "warning")
            else:
                self.batches.operation = OperationState.error(
                    result.error or "Batch failed.", can_retry=True
                )
                self.set_shell_status(self.batches.operation.message, "error")
        except Exception as exc:
            self.batches.operation = OperationState.error(str(exc))
            self.set_shell_status(str(exc), "error")

    def _batch_status_callback(self, message: str, tone: str) -> None:
        self.batches.operation = OperationState.running(message, is_blocking=True)
        self.set_shell_status(message, tone)

    def refresh_files(self) -> None:
        items = self.app.list_files(self.files.selected_category)
        self.files.items = items
        self.files.current_folder = str(self.app.folder_for_category(self.files.selected_category))
        if items:
            self.files.operation = OperationState.idle(
                f"Showing {len(items)} recent {self.files.selected_category} files."
            )
        else:
            self.files.operation = OperationState.idle("No managed files in this category yet.")

    def change_file_category(self, category: FileCategory) -> None:
        self.files.selected_category = category
        self.refresh_files()

    def open_file(self, path: str) -> None:
        try:
            self.app.open_file(Path(path))
            self.files.operation = OperationState.success("Opened file.")
            self.set_shell_status("Opened file.", "success")
        except Exception as exc:
            self.files.operation = OperationState.error(str(exc))
            self.set_shell_status(str(exc), "error")

    def open_current_folder(self) -> None:
        try:
            folder = self.app.open_folder(self.files.selected_category)
            self.files.current_folder = str(folder)
            self.files.operation = OperationState.success("Opened folder.")
            self.set_shell_status("Opened folder.", "success")
        except Exception as exc:
            self.files.operation = OperationState.error(str(exc))
            self.set_shell_status(str(exc), "error")

    def delete_file(self, path: str) -> None:
        deleted = self.app.delete_file(Path(path))
        self.refresh_files()
        self.history.entries = self.app.list_history()
        self.files.operation = (
            OperationState.success("File deleted.")
            if deleted
            else OperationState.error("File could not be deleted.")
        )
        self.set_shell_status(self.files.operation.message, "success" if deleted else "error")

    def refresh_history(self) -> None:
        self.history.entries = self.app.list_history()
        self.history.operation = OperationState.idle(
            f"{len(self.history.entries)} recorded runs loaded."
            if self.history.entries
            else "No execution history recorded yet."
        )

    def delete_history_entry(self, entry_id: str) -> None:
        deleted = self.app.delete_history_entry(entry_id)
        self.history.entries = self.app.list_history()
        self.history.operation = (
            OperationState.success("History entry deleted.")
            if deleted
            else OperationState.error("History entry could not be deleted.")
        )
        self.set_shell_status(self.history.operation.message, "success" if deleted else "error")

    def save_settings(self) -> None:
        self.settings.operation = OperationState.validating("Saving settings...")
        try:
            settings = Settings(
                storage_root=self.settings.storage_root or str(APP_DATA_ROOT),
                export_retention_days=int(self.settings.export_retention_text or "30"),
                history_retention_days=int(self.settings.history_retention_text or "90"),
                debug_log_retention_days=int(self.settings.debug_log_retention_text or "30"),
                windows_event_logging_enabled=bool(self.settings.windows_event_logging_enabled),
            )
        except ValueError:
            self.settings.operation = OperationState.error(
                "Retention values must be whole numbers."
            )
            self.set_shell_status(self.settings.operation.message, "error")
            return

        health = self.app.save_settings(settings)
        self.settings.audit_status = health
        self.connection.audit_status = health
        self.settings.operation = OperationState.success("Settings saved.")
        self.set_shell_status("Settings saved.", "success")

    def run_cleanup(self) -> None:
        self.settings.operation = OperationState.running("Running cleanup...", is_blocking=True)
        self.set_shell_status("Running cleanup...", "info")
        self.page.run_thread(self._cleanup_worker)

    def _cleanup_worker(self) -> None:
        try:
            summary = self.app.run_cleanup(trigger_mode="manual")
            self.history.entries = self.app.list_history()
            self.refresh_files()
            self.settings.operation = OperationState.success(
                "Cleanup complete: "
                f"exports={summary['exports_removed']}, "
                f"history={summary['history_removed']}, "
                f"logs={summary['logs_removed']}."
            )
            self.set_shell_status(self.settings.operation.message, "success")
        except Exception as exc:
            self.settings.operation = OperationState.error(str(exc))
            self.set_shell_status(str(exc), "error")
