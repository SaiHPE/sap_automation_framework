"""Core domain models for the SAP Automation desktop app."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any, Literal
from uuid import uuid4

from src.utils.constants import APP_DATA_ROOT


LOGIN_STRATEGY_EXISTING_SESSION = "existing_session"
LOGIN_STRATEGY_PROMPT_PASSWORD = "prompt_password"
LOGIN_STRATEGY_STORED_PASSWORD = "stored_password"

SUPPORTED_LOGIN_STRATEGIES = (
    LOGIN_STRATEGY_EXISTING_SESSION,
    LOGIN_STRATEGY_PROMPT_PASSWORD,
    LOGIN_STRATEGY_STORED_PASSWORD,
)

FileCategory = Literal["excel", "screenshots", "pdf"]


def now_iso() -> str:
    """Return the current timestamp as ISO text."""
    return datetime.now().isoformat()


@dataclass(slots=True, frozen=True)
class SapConnection:
    """SAP landscape entry used for connection matching and display."""

    id: str
    name: str
    sid: str
    server: str
    uuid: str = ""


@dataclass(slots=True, frozen=True)
class Profile:
    """Persisted execution profile."""

    id: str
    name: str
    connection_id: str
    connection_name: str
    sid: str
    server: str
    client: str
    username: str
    language: str
    login_strategy: str


@dataclass(slots=True, frozen=True)
class ProfileDraft:
    """Editable profile data before persistence."""

    id: str = ""
    name: str = ""
    connection_id: str = ""
    connection_name: str = ""
    sid: str = ""
    server: str = ""
    client: str = "100"
    username: str = ""
    language: str = "EN"
    login_strategy: str = LOGIN_STRATEGY_EXISTING_SESSION

    @classmethod
    def empty(cls) -> "ProfileDraft":
        return cls()

    def build(self) -> Profile:
        return Profile(
            id=(self.id or str(uuid4())).strip(),
            name=(self.name or "").strip(),
            connection_id=(self.connection_id or "").strip(),
            connection_name=(self.connection_name or "").strip(),
            sid=(self.sid or "").strip(),
            server=(self.server or "").strip(),
            client=(self.client or "100").strip() or "100",
            username=(self.username or "").strip(),
            language=(self.language or "EN").strip().upper() or "EN",
            login_strategy=(
                self.login_strategy
                if self.login_strategy in SUPPORTED_LOGIN_STRATEGIES
                else LOGIN_STRATEGY_EXISTING_SESSION
            ),
        )

    @classmethod
    def from_profile(cls, profile: Profile) -> "ProfileDraft":
        return cls(
            id=profile.id,
            name=profile.name,
            connection_id=profile.connection_id,
            connection_name=profile.connection_name,
            sid=profile.sid,
            server=profile.server,
            client=profile.client,
            username=profile.username,
            language=profile.language,
            login_strategy=profile.login_strategy,
        )


@dataclass(slots=True, frozen=True)
class Batch:
    """Persisted batch bound to a required profile."""

    id: str
    name: str
    profile_id: str
    transactions: tuple[str, ...]
    schedule_times: tuple[str, ...] = ()
    enabled: bool = False


@dataclass(slots=True, frozen=True)
class BatchDraft:
    """Editable batch configuration."""

    id: str = ""
    name: str = ""
    profile_id: str = ""
    transactions: tuple[str, ...] = ()
    schedule_times: tuple[str, ...] = ()
    enabled: bool = False

    @classmethod
    def empty(cls) -> "BatchDraft":
        return cls()

    def build(self) -> Batch:
        return Batch(
            id=(self.id or str(uuid4())).strip(),
            name=(self.name or "").strip(),
            profile_id=(self.profile_id or "").strip(),
            transactions=tuple(item.strip().upper() for item in self.transactions if item),
            schedule_times=tuple(item.strip() for item in self.schedule_times if item),
            enabled=bool(self.enabled),
        )

    @classmethod
    def from_batch(cls, batch: Batch) -> "BatchDraft":
        return cls(
            id=batch.id,
            name=batch.name,
            profile_id=batch.profile_id,
            transactions=batch.transactions,
            schedule_times=batch.schedule_times,
            enabled=batch.enabled,
        )


@dataclass(slots=True, frozen=True)
class Settings:
    """Managed runtime settings."""

    storage_root: str = str(APP_DATA_ROOT)
    export_retention_days: int = 30
    history_retention_days: int = 90
    debug_log_retention_days: int = 30
    windows_event_logging_enabled: bool = True

    def to_dict(self) -> dict[str, Any]:
        return {
            "storage_root": self.storage_root,
            "export_retention_days": self.export_retention_days,
            "history_retention_days": self.history_retention_days,
            "debug_log_retention_days": self.debug_log_retention_days,
            "windows_event_logging_enabled": self.windows_event_logging_enabled,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any] | None) -> "Settings":
        data = data or {}
        return cls(
            storage_root=str(data.get("storage_root", APP_DATA_ROOT)),
            export_retention_days=int(data.get("export_retention_days", 30)),
            history_retention_days=int(data.get("history_retention_days", 90)),
            debug_log_retention_days=int(data.get("debug_log_retention_days", 30)),
            windows_event_logging_enabled=bool(data.get("windows_event_logging_enabled", True)),
        )


@dataclass(slots=True, frozen=True)
class HistoryEntry:
    """Recorded execution history item."""

    id: str
    timestamp: str
    transaction: str
    status: str
    excel: str = ""
    screenshot: str = ""
    pdf: str = ""
    error: str = ""
    batch: str = ""


@dataclass(slots=True, frozen=True)
class FileRecord:
    """Managed file surfaced in the UI."""

    category: FileCategory
    kind: str
    path: Path
    size_bytes: int
    modified_at: datetime


@dataclass(slots=True, frozen=True)
class CredentialStatus:
    """Status of stored-password support for a profile."""

    available: bool
    has_password: bool
    message: str


@dataclass(slots=True, frozen=True)
class HealthStatus:
    """Health state for a platform integration."""

    available: bool
    source: str = ""
    reason: str = ""


@dataclass(slots=True, frozen=True)
class ExecutionContext:
    """Current connected execution context."""

    sap_connected: bool = False
    current_user: str = ""
    active_profile_id: str = ""
    active_profile_name: str = ""
    active_connection: SapConnection | None = None
    audit_session_id: str = ""

    @classmethod
    def disconnected(cls) -> "ExecutionContext":
        return cls()


@dataclass(slots=True, frozen=True)
class OperationState:
    """Current operation state for a feature panel."""

    status: str = "idle"
    message: str = ""
    detail: str = ""
    started_at: str = ""
    finished_at: str = ""
    is_blocking: bool = False
    can_retry: bool = False

    @classmethod
    def idle(cls, message: str = "", detail: str = "") -> "OperationState":
        return cls(status="idle", message=message, detail=detail)

    @classmethod
    def validating(cls, message: str, detail: str = "") -> "OperationState":
        return cls(
            status="validating",
            message=message,
            detail=detail,
            started_at=now_iso(),
            is_blocking=True,
        )

    @classmethod
    def running(
        cls, message: str, detail: str = "", *, is_blocking: bool = True
    ) -> "OperationState":
        return cls(
            status="running",
            message=message,
            detail=detail,
            started_at=now_iso(),
            is_blocking=is_blocking,
        )

    @classmethod
    def success(cls, message: str, detail: str = "") -> "OperationState":
        return cls(
            status="success",
            message=message,
            detail=detail,
            started_at=now_iso(),
            finished_at=now_iso(),
        )

    @classmethod
    def error(
        cls, message: str, detail: str = "", *, can_retry: bool = True
    ) -> "OperationState":
        return cls(
            status="error",
            message=message,
            detail=detail,
            started_at=now_iso(),
            finished_at=now_iso(),
            can_retry=can_retry,
        )


@dataclass(slots=True, frozen=True)
class ConnectResult:
    """Outcome of a profile connection attempt."""

    success: bool
    message: str
    tone: str
    context: ExecutionContext = field(default_factory=ExecutionContext.disconnected)


@dataclass(slots=True, frozen=True)
class RunRequest:
    """Request for running a single transaction."""

    transaction_code: str
    capture_screenshot: bool = True
    generate_pdf: bool = False


@dataclass(slots=True, frozen=True)
class TransactionRunResult:
    """Outcome of one transaction run."""

    transaction_code: str
    status: str
    excel_path: Path | None = None
    screenshot_path: Path | None = None
    pdf_path: Path | None = None
    data: Any = None
    error: str = ""
    duration_seconds: float = 0.0


@dataclass(slots=True, frozen=True)
class BatchTransactionResult:
    """Result of one transaction inside a batch run."""

    tcode: str
    status: str
    data: Any = None
    screenshot_path: Path | None = None
    excel_path: Path | None = None
    error: str = ""
    duration_seconds: float = 0.0


@dataclass(slots=True, frozen=True)
class BatchRunResult:
    """Outcome of a batch run."""

    batch_name: str
    start_time: datetime
    end_time: datetime | None = None
    status: str = "running"
    transaction_results: tuple[BatchTransactionResult, ...] = ()
    pdf_path: Path | None = None
    error: str = ""

    @property
    def success_count(self) -> int:
        return sum(1 for result in self.transaction_results if result.status == "success")

    @property
    def error_count(self) -> int:
        return sum(1 for result in self.transaction_results if result.status == "error")


@dataclass(slots=True, frozen=True)
class WorkspaceSnapshot:
    """All application state required to bootstrap the presentation layer."""

    profiles: tuple[Profile, ...] = ()
    batches: tuple[Batch, ...] = ()
    connections: tuple[SapConnection, ...] = ()
    history: tuple[HistoryEntry, ...] = ()
    settings: Settings | None = None
    keyring_status: HealthStatus = field(default_factory=HealthStatus)
    audit_status: HealthStatus = field(default_factory=HealthStatus)
    execution_context: ExecutionContext = field(default_factory=ExecutionContext.disconnected)
    next_run_by_batch_id: dict[str, str] = field(default_factory=dict)
