from __future__ import annotations

from collections.abc import Callable
from contextlib import contextmanager
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any

import pytest

from src.application.facade import ApplicationFacade
from src.application.ports import StatusCallback
from src.application.runtime import RuntimeSession
from src.application.services import (
    BatchService,
    OperationsService,
    ProfileService,
    TransactionService,
    WorkspaceService,
)
from src.domain.models import (
    Batch,
    ConnectResult,
    CredentialStatus,
    ExecutionContext,
    FileCategory,
    FileRecord,
    HealthStatus,
    HistoryEntry,
    Profile,
    RunRequest,
    SapConnection,
    Settings,
    TransactionRunResult,
)


class FakeProfileRepo:
    def __init__(self, profiles: list[Profile]) -> None:
        self.profiles = {item.id: item for item in profiles}

    def list_profiles(self) -> list[Profile]:
        return list(self.profiles.values())

    def get_profile(self, profile_id: str) -> Profile | None:
        return self.profiles.get(profile_id)

    def save_profile(self, profile: Profile) -> None:
        self.profiles[profile.id] = profile

    def delete_profile(self, profile_id: str) -> bool:
        return self.profiles.pop(profile_id, None) is not None


class FakeBatchRepo:
    def __init__(self, batches: list[Batch]) -> None:
        self.batches = {item.id: item for item in batches}

    def list_batches(self) -> list[Batch]:
        return list(self.batches.values())

    def get_batch(self, batch_id: str) -> Batch | None:
        return self.batches.get(batch_id)

    def save_batch(self, batch: Batch) -> None:
        self.batches[batch.id] = batch

    def delete_batch(self, batch_id: str) -> bool:
        return self.batches.pop(batch_id, None) is not None


class FakeSettingsRepo:
    def __init__(self) -> None:
        self.settings = Settings(storage_root="C:/Temp")

    def load(self) -> Settings:
        return self.settings

    def save(self, settings: Settings) -> None:
        self.settings = settings


class FakeHistoryRepo:
    def __init__(self) -> None:
        self.entries: list[HistoryEntry] = []
        self.cleared: list[str] = []

    def list_entries(self) -> list[HistoryEntry]:
        return list(self.entries)

    def add_entry(self, entry: HistoryEntry) -> HistoryEntry:
        self.entries.insert(0, entry)
        return entry

    def delete_entry(self, entry_id: str) -> bool:
        before = len(self.entries)
        self.entries = [item for item in self.entries if item.id != entry_id]
        return len(self.entries) != before

    def clear_artifact_references(self, artifact_path: Path) -> bool:
        self.cleared.append(str(artifact_path))
        return True

    def prune_older_than(self, days: int) -> int:
        return 0


class FakeCredentialStore:
    def __init__(self, passwords: dict[str, str] | None = None, available: bool = True) -> None:
        self.passwords = passwords or {}
        self.available = available

    def health(self) -> HealthStatus:
        return HealthStatus(self.available, "keyring", "" if self.available else "Unavailable")

    def status(self, profile_id: str) -> CredentialStatus:
        return CredentialStatus(self.available, bool(self.passwords.get(profile_id)), "status")

    def get_password(self, profile_id: str) -> str:
        return self.passwords.get(profile_id, "")

    def set_password(self, profile_id: str, password: str) -> None:
        self.passwords[profile_id] = password

    def delete_password(self, profile_id: str) -> bool:
        return self.passwords.pop(profile_id, None) is not None


class FakeSapGateway:
    def __init__(self) -> None:
        self.requests: list[dict[str, str]] = []
        self.connect_calls: list[dict[str, str]] = []
        self.next_connect_result: ConnectResult | None = None
        self.next_transaction_result = TransactionRunResult(
            transaction_code="SM50", status="success"
        )

    def list_connections(self) -> list[SapConnection]:
        return []

    def connect(
        self,
        profile: Profile,
        *,
        password: str = "",
        status_callback: StatusCallback | None = None,
        audit_session_id: str = "",
    ) -> ConnectResult:
        self.connect_calls.append(
            {
                "profile_id": profile.id,
                "password": password,
                "audit_session_id": audit_session_id,
            }
        )
        if status_callback:
            status_callback("Connected", "success")
        if self.next_connect_result is not None:
            return self.next_connect_result
        return ConnectResult(
            success=True,
            message="Connected",
            tone="success",
            context=ExecutionContext(
                sap_connected=True,
                current_user=profile.username,
                active_profile_id=profile.id,
                active_profile_name=profile.name,
                active_connection=SapConnection(
                    id=profile.connection_id,
                    name=profile.connection_name,
                    sid=profile.sid,
                    server=profile.server,
                ),
                audit_session_id=audit_session_id,
            ),
        )

    def run_transaction(
        self,
        profile: Profile,
        request: RunRequest,
        *,
        audit_session_id: str = "",
        operation_id: str = "",
        batch_name: str = "",
        trigger_mode: str = "manual",
        status_callback: StatusCallback | None = None,
    ) -> TransactionRunResult:
        self.requests.append(
            {
                "profile_id": profile.id,
                "transaction_code": request.transaction_code,
                "audit_session_id": audit_session_id,
                "operation_id": operation_id,
                "batch_name": batch_name,
                "trigger_mode": trigger_mode,
            }
        )
        if status_callback:
            status_callback(f"Running {request.transaction_code}", "info")
        return replace(self.next_transaction_result, transaction_code=request.transaction_code)


class FakeFileGateway:
    def __init__(self) -> None:
        self.deleted: list[str] = []

    def storage_root(self) -> Path:
        return Path("C:/Temp")

    def folder_for_category(self, category: FileCategory) -> Path:
        return Path("C:/Temp") / category

    def list_files(self, category: FileCategory, limit: int = 20) -> list[FileRecord]:
        return []

    def open_path(self, path: Path) -> None:
        return None

    def delete_file(self, path: Path) -> bool:
        self.deleted.append(str(path))
        return True

    def delete_files_older_than(self, root: Path, days: int) -> int:
        return 0


class FakeSchedulerGateway:
    def __init__(self) -> None:
        self.started = 0
        self.jobs: list[tuple[str, int, int, Callable[[], None]]] = []

    def start(self) -> None:
        self.started += 1

    def schedule_daily(
        self,
        job_id: str,
        hour: int,
        minute: int,
        callback: Callable[[], None],
    ) -> None:
        self.jobs.append((job_id, hour, minute, callback))

    def unschedule_prefix(self, prefix: str) -> None:
        self.jobs = [job for job in self.jobs if not job[0].startswith(prefix)]

    def next_run_for_prefix(self, prefix: str) -> str:
        if any(job[0].startswith(prefix) for job in self.jobs):
            return "2026-03-28 08:00"
        return "Manual"


class FakeAuditSink:
    def __init__(self) -> None:
        self.events: list[tuple[str, str, dict[str, Any]]] = []
        self._scope_stack: list[dict[str, Any]] = [{}]

    def initialize(self, settings: Settings) -> HealthStatus:
        return HealthStatus(True, "audit", "")

    def record(self, action: str, result: str, **payload: Any) -> None:
        merged = dict(self._scope_stack[-1])
        merged.update(payload)
        self.events.append((action, result, merged))

    @contextmanager
    def scope(self, **payload: Any):
        merged = dict(self._scope_stack[-1])
        merged.update(payload)
        self._scope_stack.append(merged)
        try:
            yield merged
        finally:
            self._scope_stack.pop()


@dataclass
class FacadeHarness:
    facade: ApplicationFacade
    runtime: RuntimeSession
    batches: FakeBatchRepo
    history: FakeHistoryRepo
    files: FakeFileGateway
    audit: FakeAuditSink
    sap: FakeSapGateway
    scheduler: FakeSchedulerGateway


def build_facade(
    *,
    profiles: list[Profile],
    batches: list[Batch],
    passwords: dict[str, str] | None = None,
    runtime: RuntimeSession | None = None,
) -> FacadeHarness:
    runtime_session = runtime if runtime is not None else RuntimeSession()
    profile_repo = FakeProfileRepo(profiles)
    batch_repo = FakeBatchRepo(batches)
    settings_repo = FakeSettingsRepo()
    history_repo = FakeHistoryRepo()
    credential_store = FakeCredentialStore(passwords=passwords or {})
    sap_gateway = FakeSapGateway()
    file_gateway = FakeFileGateway()
    scheduler_gateway = FakeSchedulerGateway()
    audit_sink = FakeAuditSink()

    facade = ApplicationFacade(
        workspace_service=WorkspaceService(
            profile_repository=profile_repo,
            batch_repository=batch_repo,
            settings_repository=settings_repo,
            history_repository=history_repo,
            credential_store=credential_store,
            sap_gateway=sap_gateway,
            file_gateway=file_gateway,
            audit_sink=audit_sink,
            runtime_session=runtime_session,
        ),
        profile_service=ProfileService(
            profile_repository=profile_repo,
            batch_repository=batch_repo,
            credential_store=credential_store,
            sap_gateway=sap_gateway,
            audit_sink=audit_sink,
            runtime_session=runtime_session,
        ),
        transaction_service=TransactionService(
            profile_repository=profile_repo,
            history_repository=history_repo,
            sap_gateway=sap_gateway,
            runtime_session=runtime_session,
        ),
        batch_service=BatchService(
            profile_repository=profile_repo,
            batch_repository=batch_repo,
            history_repository=history_repo,
            sap_gateway=sap_gateway,
            scheduler_gateway=scheduler_gateway,
            audit_sink=audit_sink,
            runtime_session=runtime_session,
        ),
        operations_service=OperationsService(
            settings_repository=settings_repo,
            history_repository=history_repo,
            file_gateway=file_gateway,
            audit_sink=audit_sink,
        ),
    )
    return FacadeHarness(
        facade=facade,
        runtime=runtime_session,
        batches=batch_repo,
        history=history_repo,
        files=file_gateway,
        audit=audit_sink,
        sap=sap_gateway,
        scheduler=scheduler_gateway,
    )


@pytest.fixture
def profile() -> Profile:
    return Profile(
        id="profile-1",
        name="PRD Ops",
        connection_id="conn-1",
        connection_name="PRD",
        sid="PRD",
        server="prd.example.local",
        client="100",
        username="demo",
        language="EN",
        login_strategy="stored_password",
    )


@pytest.fixture
def harness(profile: Profile) -> FacadeHarness:
    return build_facade(
        profiles=[profile],
        batches=[
            Batch(
                id="batch-1",
                name="Morning",
                profile_id=profile.id,
                transactions=("SM50", "DB02"),
                schedule_times=("08:00",),
                enabled=True,
            )
        ],
    )


def test_connect_profile_requires_stored_password_when_strategy_needs_it(
    harness: FacadeHarness,
) -> None:
    with pytest.raises(ValueError, match="No stored password exists"):
        harness.facade.connect_profile("profile-1")


def test_run_batch_now_requires_matching_active_profile(
    harness: FacadeHarness,
    profile: Profile,
) -> None:
    harness.runtime.set_context(
        ExecutionContext(
            sap_connected=True,
            current_user=profile.username,
            active_profile_id="different-profile",
            active_profile_name="Different",
            active_connection=None,
            audit_session_id="audit-1",
        )
    )

    with pytest.raises(RuntimeError, match="Connect with profile"):
        harness.facade.run_batch_now("batch-1")


def test_delete_file_clears_history_references_and_audits(harness: FacadeHarness) -> None:
    assert harness.facade.delete_file(Path("C:/Temp/export.xlsx")) is True
    assert harness.history.cleared == ["C:\\Temp\\export.xlsx"]
    assert harness.files.deleted == ["C:\\Temp\\export.xlsx"]
    assert harness.audit.events[-1][0] == "file_delete"


def test_connect_profile_uses_prompt_password_when_strategy_requires_it(profile: Profile) -> None:
    prompt_profile = replace(profile, id="profile-2", login_strategy="prompt_password")
    harness = build_facade(profiles=[prompt_profile], batches=[])

    context = harness.facade.connect_profile(prompt_profile.id, prompt_password="secret")

    assert context.sap_connected is True
    assert harness.sap.connect_calls[-1]["password"] == "secret"


def test_run_scheduled_batch_returns_failure_when_no_matching_session_exists(
    harness: FacadeHarness,
) -> None:
    harness.sap.next_transaction_result = TransactionRunResult(
        transaction_code="SM50",
        status="error",
        error="No ready SAP session found for profile 'PRD Ops'.",
    )

    result = harness.facade.run_scheduled_batch("batch-1")

    assert result.status == "failed"
    assert result.transaction_results[0].status == "error"


def test_delete_profile_removes_dependent_batches_and_connected_runtime(profile: Profile) -> None:
    runtime = RuntimeSession()
    harness = build_facade(
        profiles=[profile],
        batches=[
            Batch(
                id="batch-1",
                name="Morning",
                profile_id=profile.id,
                transactions=("SM50",),
                schedule_times=("08:00",),
                enabled=True,
            )
        ],
        runtime=runtime,
    )
    runtime.set_context(
        ExecutionContext(
            sap_connected=True,
            current_user=profile.username,
            active_profile_id=profile.id,
            active_profile_name=profile.name,
            active_connection=None,
            audit_session_id="audit-1",
        )
    )

    deleted = harness.facade.delete_profile(profile.id)

    assert deleted is True
    assert harness.batches.list_batches() == []
    assert runtime.execution_context.sap_connected is False


def test_start_scheduler_schedules_batches_and_cleanup(harness: FacadeHarness) -> None:
    harness.facade.start_scheduler()

    assert harness.scheduler.started == 1
    job_ids = [job[0] for job in harness.scheduler.jobs]
    assert "batch_batch-1_0" in job_ids
    assert "retention_cleanup" in job_ids


def test_run_transaction_records_history_entry(
    harness: FacadeHarness,
    profile: Profile,
) -> None:
    harness.runtime.set_context(
        ExecutionContext(
            sap_connected=True,
            current_user=profile.username,
            active_profile_id=profile.id,
            active_profile_name=profile.name,
            active_connection=None,
            audit_session_id="audit-1",
        )
    )

    result = harness.facade.run_transaction(RunRequest(transaction_code="SM50"))

    assert result.transaction_code == "SM50"
    assert harness.history.entries[0].transaction == "SM50"


def test_connect_profile_existing_session_audits_lifecycle(profile: Profile) -> None:
    existing_profile = replace(profile, login_strategy="existing_session")
    harness = build_facade(profiles=[existing_profile], batches=[])

    context = harness.facade.connect_profile(existing_profile.id)

    assert context.sap_connected is True
    assert [event[:2] for event in harness.audit.events] == [
        ("sap_connect_start", "started"),
        ("sap_connect_end", "success"),
    ]
    start_payload = harness.audit.events[0][2]
    end_payload = harness.audit.events[1][2]
    assert start_payload["audit_session_id"] == end_payload["audit_session_id"]
    assert start_payload["system_name"] == existing_profile.connection_name
    assert end_payload["sap_user"] == existing_profile.username


def test_connect_profile_failure_audits_end_with_same_session(profile: Profile) -> None:
    existing_profile = replace(profile, login_strategy="existing_session")
    harness = build_facade(profiles=[existing_profile], batches=[])
    harness.sap.next_connect_result = ConnectResult(
        success=False,
        message="No logged-in SAP session found.",
        tone="warning",
    )

    with pytest.raises(RuntimeError, match="No logged-in SAP session found"):
        harness.facade.connect_profile(existing_profile.id)

    assert [event[:2] for event in harness.audit.events] == [
        ("sap_connect_start", "started"),
        ("sap_connect_end", "failure"),
    ]
    start_payload = harness.audit.events[0][2]
    end_payload = harness.audit.events[1][2]
    assert start_payload["audit_session_id"] == end_payload["audit_session_id"]
    assert end_payload["details"]["message"] == "No logged-in SAP session found."


def test_disconnect_audits_connected_session(profile: Profile) -> None:
    runtime = RuntimeSession()
    runtime.set_context(
        ExecutionContext(
            sap_connected=True,
            current_user=profile.username,
            active_profile_id=profile.id,
            active_profile_name=profile.name,
            active_connection=SapConnection(
                id=profile.connection_id,
                name=profile.connection_name,
                sid=profile.sid,
                server=profile.server,
            ),
            audit_session_id="audit-1",
        )
    )
    harness = build_facade(profiles=[profile], batches=[], runtime=runtime)

    context = harness.facade.disconnect()

    assert context.sap_connected is False
    assert harness.audit.events[-1][:2] == ("sap_disconnect", "success")
    assert harness.audit.events[-1][2]["audit_session_id"] == "audit-1"
    assert harness.audit.events[-1][2]["system_name"] == profile.connection_name
    assert harness.audit.events[-1][2]["sap_user"] == profile.username


def test_disconnect_without_active_session_skips_audit(harness: FacadeHarness) -> None:
    context = harness.facade.disconnect()

    assert context.sap_connected is False
    assert harness.audit.events == []


def test_run_transaction_passes_operation_id_to_gateway(
    harness: FacadeHarness,
    profile: Profile,
) -> None:
    harness.runtime.set_context(
        ExecutionContext(
            sap_connected=True,
            current_user=profile.username,
            active_profile_id=profile.id,
            active_profile_name=profile.name,
            active_connection=None,
            audit_session_id="audit-1",
        )
    )

    harness.facade.run_transaction(RunRequest(transaction_code="SM50"))

    assert harness.sap.requests[-1]["audit_session_id"] == "audit-1"
    assert harness.sap.requests[-1]["operation_id"] != ""
    assert harness.sap.requests[-1]["batch_name"] == ""
    assert harness.sap.requests[-1]["trigger_mode"] == "manual"


def test_run_batch_now_reuses_connected_session_and_batch_operation_id(
    harness: FacadeHarness,
    profile: Profile,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    harness.runtime.set_context(
        ExecutionContext(
            sap_connected=True,
            current_user=profile.username,
            active_profile_id=profile.id,
            active_profile_name=profile.name,
            active_connection=SapConnection(
                id=profile.connection_id,
                name=profile.connection_name,
                sid=profile.sid,
                server=profile.server,
            ),
            audit_session_id="audit-1",
        )
    )
    monkeypatch.setattr(
        "src.application.services.create_batch_report",
        lambda batch_result: Path("C:/Temp/batch.pdf"),
    )

    result = harness.facade.run_batch_now("batch-1")

    assert result.status == "success"
    assert {item["audit_session_id"] for item in harness.sap.requests} == {"audit-1"}
    operation_ids = {item["operation_id"] for item in harness.sap.requests}
    assert len(operation_ids) == 1
    assert "" not in operation_ids
    assert {item["batch_name"] for item in harness.sap.requests} == {"Morning"}
    assert harness.audit.events[0][:2] == ("batch_start", "started")
    assert harness.audit.events[-1][:2] == ("batch_end", "success")
    assert harness.audit.events[0][2]["audit_session_id"] == "audit-1"
    assert harness.audit.events[-1][2]["audit_session_id"] == "audit-1"
    assert harness.audit.events[0][2]["operation_id"] == next(iter(operation_ids))


def test_run_scheduled_batch_uses_single_batch_correlation(
    harness: FacadeHarness,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        "src.application.services.create_batch_report",
        lambda batch_result: Path("C:/Temp/batch.pdf"),
    )

    result = harness.facade.run_scheduled_batch("batch-1")

    assert result.status == "success"
    session_ids = {item["audit_session_id"] for item in harness.sap.requests}
    operation_ids = {item["operation_id"] for item in harness.sap.requests}
    assert len(session_ids) == 1
    assert len(operation_ids) == 1
    assert "" not in session_ids
    assert "" not in operation_ids
    assert {item["trigger_mode"] for item in harness.sap.requests} == {"scheduled"}
    assert harness.audit.events[0][:2] == ("batch_start", "started")
    assert harness.audit.events[-1][:2] == ("batch_end", "success")
    assert harness.audit.events[0][2]["audit_session_id"] == next(iter(session_ids))
    assert harness.audit.events[-1][2]["operation_id"] == next(iter(operation_ids))
