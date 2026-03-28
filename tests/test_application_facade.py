from dataclasses import replace
from datetime import datetime
from pathlib import Path

import pytest

from src.application.facade import ApplicationFacade
from src.application.runtime import RuntimeSession
from src.domain.models import (
    Batch,
    ConnectResult,
    CredentialStatus,
    ExecutionContext,
    HealthStatus,
    HistoryEntry,
    Profile,
    RunRequest,
    Settings,
    TransactionRunResult,
)


class FakeProfileRepo:
    def __init__(self, profiles):
        self.profiles = {item.id: item for item in profiles}

    def list_profiles(self):
        return list(self.profiles.values())

    def get_profile(self, profile_id):
        return self.profiles.get(profile_id)

    def save_profile(self, profile):
        self.profiles[profile.id] = profile

    def delete_profile(self, profile_id):
        return self.profiles.pop(profile_id, None) is not None


class FakeBatchRepo:
    def __init__(self, batches):
        self.batches = {item.id: item for item in batches}

    def list_batches(self):
        return list(self.batches.values())

    def get_batch(self, batch_id):
        return self.batches.get(batch_id)

    def save_batch(self, batch):
        self.batches[batch.id] = batch

    def delete_batch(self, batch_id):
        return self.batches.pop(batch_id, None) is not None


class FakeSettingsRepo:
    def __init__(self):
        self.settings = Settings(storage_root="C:/Temp")

    def load(self):
        return self.settings

    def save(self, settings):
        self.settings = settings


class FakeHistoryRepo:
    def __init__(self):
        self.entries = []
        self.cleared = []

    def list_entries(self):
        return list(self.entries)

    def add_entry(self, entry):
        self.entries.insert(0, entry)
        return entry

    def delete_entry(self, entry_id):
        before = len(self.entries)
        self.entries = [item for item in self.entries if item.id != entry_id]
        return len(self.entries) != before

    def clear_artifact_references(self, artifact_path):
        self.cleared.append(str(artifact_path))
        return True

    def prune_older_than(self, days):
        return 0


class FakeCredentialStore:
    def __init__(self, passwords=None, available=True):
        self.passwords = passwords or {}
        self.available = available

    def health(self):
        return HealthStatus(self.available, "keyring", "" if self.available else "Unavailable")

    def status(self, profile_id):
        return CredentialStatus(self.available, bool(self.passwords.get(profile_id)), "status")

    def get_password(self, profile_id):
        return self.passwords.get(profile_id, "")

    def set_password(self, profile_id, password):
        self.passwords[profile_id] = password

    def delete_password(self, profile_id):
        return self.passwords.pop(profile_id, None) is not None


class FakeSapGateway:
    def __init__(self):
        self.requests = []
        self.connect_calls = []
        self.next_transaction_result = TransactionRunResult(
            transaction_code="SM50", status="success"
        )

    def list_connections(self):
        return []

    def connect(self, profile, *, password="", status_callback=None, audit_session_id=""):
        self.connect_calls.append(
            {
                "profile_id": profile.id,
                "password": password,
                "audit_session_id": audit_session_id,
            }
        )
        return ConnectResult(
            success=True,
            message="Connected",
            tone="success",
            context=ExecutionContext(
                sap_connected=True,
                current_user=profile.username,
                active_profile_id=profile.id,
                active_profile_name=profile.name,
                active_connection=None,
                audit_session_id=audit_session_id,
            ),
        )

    def run_transaction(
        self,
        profile,
        request,
        *,
        audit_session_id="",
        trigger_mode="manual",
        status_callback=None,
    ):
        self.requests.append((profile.id, request.transaction_code, trigger_mode))
        return replace(self.next_transaction_result, transaction_code=request.transaction_code)


class FakeFileGateway:
    def __init__(self):
        self.deleted = []

    def storage_root(self):
        return Path("C:/Temp")

    def folder_for_category(self, category):
        return Path("C:/Temp") / category

    def list_files(self, category, limit=20):
        return []

    def open_path(self, path):
        return None

    def delete_file(self, path):
        self.deleted.append(str(path))
        return True

    def delete_files_older_than(self, root, days):
        return 0


class FakeSchedulerGateway:
    def start(self):
        return None

    def schedule_daily(self, job_id, hour, minute, callback):
        return None

    def unschedule_prefix(self, prefix):
        return None

    def next_run_for_prefix(self, prefix):
        return "Manual"


class FakeAuditSink:
    def __init__(self):
        self.events = []

    def initialize(self, settings):
        return HealthStatus(True, "audit", "")

    def record(self, action, result, **payload):
        self.events.append((action, result, payload))


@pytest.fixture
def profile():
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
def facade(profile):
    return ApplicationFacade(
        profile_repository=FakeProfileRepo([profile]),
        batch_repository=FakeBatchRepo(
            [
                Batch(
                    id="batch-1",
                    name="Morning",
                    profile_id=profile.id,
                    transactions=("SM50", "DB02"),
                    schedule_times=("08:00",),
                    enabled=True,
                )
            ]
        ),
        settings_repository=FakeSettingsRepo(),
        history_repository=FakeHistoryRepo(),
        credential_store=FakeCredentialStore(passwords={}),
        sap_gateway=FakeSapGateway(),
        file_gateway=FakeFileGateway(),
        scheduler_gateway=FakeSchedulerGateway(),
        audit_sink=FakeAuditSink(),
        runtime_session=RuntimeSession(),
    )


def test_connect_profile_requires_stored_password_when_strategy_needs_it(facade):
    with pytest.raises(ValueError, match="No stored password exists"):
        facade.connect_profile("profile-1")


def test_run_batch_now_requires_matching_active_profile(facade, profile):
    facade._runtime.set_context(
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
        facade.run_batch_now("batch-1")


def test_delete_file_clears_history_references_and_audits(facade):
    assert facade.delete_file(Path("C:/Temp/export.xlsx")) is True
    assert facade._history.cleared == ["C:\\Temp\\export.xlsx"]
    assert facade._files.deleted == ["C:\\Temp\\export.xlsx"]
    assert facade._audit.events[-1][0] == "file_delete"


def test_connect_profile_uses_prompt_password_when_strategy_requires_it(profile):
    prompt_profile = replace(profile, id="profile-2", login_strategy="prompt_password")
    sap_gateway = FakeSapGateway()
    facade = ApplicationFacade(
        profile_repository=FakeProfileRepo([prompt_profile]),
        batch_repository=FakeBatchRepo([]),
        settings_repository=FakeSettingsRepo(),
        history_repository=FakeHistoryRepo(),
        credential_store=FakeCredentialStore(passwords={}),
        sap_gateway=sap_gateway,
        file_gateway=FakeFileGateway(),
        scheduler_gateway=FakeSchedulerGateway(),
        audit_sink=FakeAuditSink(),
        runtime_session=RuntimeSession(),
    )

    context = facade.connect_profile(prompt_profile.id, prompt_password="secret")

    assert context.sap_connected is True
    assert sap_gateway.connect_calls[-1]["password"] == "secret"


def test_run_scheduled_batch_returns_failure_when_no_matching_session_exists(facade):
    facade._sap.next_transaction_result = TransactionRunResult(
        transaction_code="SM50",
        status="error",
        error="No ready SAP session found for profile 'PRD Ops'.",
    )

    result = facade.run_scheduled_batch("batch-1")

    assert result.status == "failed"
    assert result.transaction_results[0].status == "error"
