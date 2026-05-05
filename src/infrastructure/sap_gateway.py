"""Serialized SAP GUI scripting adapter."""

from __future__ import annotations

import logging
import threading
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from src.core.sap_utils import (
    connection_is_disabled_by_server,
    ensure_running_application,
    get_running_application,
    get_session_connection_context,
    load_sap_connections,
    session_is_login_screen,
    session_is_ready,
    wait_for_session_element,
)
from src.core.sap_utils import (
    find_matching_connection as sap_find_matching_connection,
)
from src.core.screenshot import capture_sap_window
from src.domain.models import (
    ConnectResult,
    ExecutionContext,
    Profile,
    RunRequest,
    SapConnection,
    TransactionRunResult,
)
from src.export.pdf import create_report
from src.infrastructure.sap.transactions.registry import run_transaction
from src.utils.audit import audit_event, audit_scope, build_audit_context
from src.utils.constants import SAP_CONNECT_TIMEOUT

logger = logging.getLogger(__name__)


def _normalize(value: str) -> str:
    return (value or "").strip().casefold()


def _session_user(session: Any) -> str:
    try:
        return (getattr(session.Info, "User", "") or "").strip()
    except Exception:
        return ""


def _connection_children(connection: Any) -> int:
    try:
        return int(connection.Children.Count)
    except Exception:
        return 0


def _iter_sessions(connection: Any):
    for index in range(_connection_children(connection)):
        try:
            yield connection.Children(index)
        except Exception:
            logger.debug("Failed to inspect SAP session %s", index, exc_info=True)


def _find_ready_session_for_user(connection: Any, username: str):
    expected_user = _normalize(username)
    for session in _iter_sessions(connection):
        if not session_is_ready(session):
            continue
        user = _session_user(session)
        if expected_user and _normalize(user) != expected_user:
            continue
        return session, user
    return None, ""


def _find_login_session(connection: Any):
    for session in _iter_sessions(connection):
        if session_is_login_screen(session):
            return session
    return None


def _wait_for_login_session(connection: Any, timeout: int = 30):
    start = time.time()
    while time.time() - start < timeout:
        session = _find_login_session(connection)
        if session:
            return session
        time.sleep(0.5)
    return None


def _build_connection_context(profile: Profile) -> dict:
    return {
        "id": profile.connection_id,
        "name": profile.connection_name,
        "sid": profile.sid,
        "server": profile.server,
        "uuid": "",
    }


def _notify(status_callback: Any, message: str, tone: str = "info") -> None:
    if status_callback:
        status_callback(message, tone)


@dataclass(slots=True)
class SessionResolution:
    session: Any | None
    user: str
    connection_context: dict[str, str]


class SapGuiGateway:
    """Infrastructure adapter responsible for all SAP COM work."""

    def __init__(self) -> None:
        self._sap_lock = threading.RLock()

    def list_connections(self) -> list[SapConnection]:
        return [
            SapConnection(
                id=item.get("id", ""),
                name=item.get("name", ""),
                sid=item.get("sid", ""),
                server=item.get("server", ""),
                uuid=item.get("uuid", ""),
            )
            for item in load_sap_connections()
        ]

    def connect(
        self,
        profile: Profile,
        *,
        password: str = "",
        status_callback=None,
        audit_session_id: str = "",
    ) -> ConnectResult:
        with self._sap_lock:
            return self._connect_serialized(
                profile,
                password=password,
                status_callback=status_callback,
                audit_session_id=audit_session_id,
            )

    def _connect_serialized(
        self,
        profile: Profile,
        *,
        password: str = "",
        status_callback=None,
        audit_session_id: str = "",
    ) -> ConnectResult:
        import pythoncom
        import win32com.client

        pythoncom.CoInitialize()
        try:
            session_resolution = self._resolve_ready_session(win32com.client, profile)
            if session_resolution.session:
                return ConnectResult(
                    success=True,
                    message=(
                        f"Connected to {profile.connection_name} as "
                        f"{session_resolution.user or profile.username}"
                    ),
                    tone="success",
                    context=self._build_execution_context(
                        profile,
                        session_resolution.user or profile.username,
                        session_resolution.connection_context,
                        audit_session_id,
                    ),
                )

            if profile.login_strategy == "existing_session":
                return ConnectResult(
                    success=False,
                    message=(
                        f"No logged-in SAP session found for profile '{profile.name}'. "
                        "Open SAP and log in with this profile first."
                    ),
                    tone="warning",
                )

            app = ensure_running_application(win32com.client)
            if not app:
                return ConnectResult(
                    success=False,
                    message="Could not open SAP GUI. Ensure SAP Logon is installed and available.",
                    tone="error",
                )

            matching_connection = sap_find_matching_connection(
                app, _build_connection_context(profile)
            )
            login_session = (
                _find_login_session(matching_connection) if matching_connection else None
            )

            if not login_session:
                try:
                    _notify(
                        status_callback, f"Opening SAP for {profile.connection_name}...", "info"
                    )
                    matching_connection = app.OpenConnection(profile.connection_name, True)
                    login_session = _wait_for_login_session(matching_connection, timeout=30)
                except Exception as exc:
                    return ConnectResult(
                        success=False,
                        message=f"SAP connection failed: {str(exc)[:120]}",
                        tone="error",
                    )

            if not login_session:
                message = "SAP login screen did not appear in time."
                if matching_connection and connection_is_disabled_by_server(matching_connection):
                    message = (
                        "SAP opened, but SAP GUI scripting is disabled for this connection. "
                        "Enable scripting before using automated login."
                    )
                return ConnectResult(success=False, message=message, tone="warning")

            _notify(status_callback, f"Submitting login for {profile.connection_name}...", "info")
            try:
                self._fill_login_fields(login_session, profile, password)
            except Exception as exc:
                return ConnectResult(
                    success=False,
                    message=f"SAP login failed: {str(exc)[:120]}",
                    tone="error",
                )

            start_time = time.time()
            while time.time() - start_time < SAP_CONNECT_TIMEOUT:
                time.sleep(1.5)
                session_resolution = self._resolve_ready_session(win32com.client, profile)
                if session_resolution.session:
                    return ConnectResult(
                        success=True,
                        message=(
                            f"Connected to {profile.connection_name} as "
                            f"{session_resolution.user or profile.username}"
                        ),
                        tone="success",
                        context=self._build_execution_context(
                            profile,
                            session_resolution.user or profile.username,
                            session_resolution.connection_context,
                            audit_session_id,
                        ),
                    )
                _notify(
                    status_callback,
                    f"Waiting for SAP login... ({int(time.time() - start_time)}s)",
                    "info",
                )

            return ConnectResult(
                success=False,
                message="SAP login did not complete before the timeout.",
                tone="warning",
            )
        finally:
            pythoncom.CoUninitialize()

    def run_transaction(
        self,
        profile: Profile,
        request: RunRequest,
        *,
        audit_session_id: str = "",
        operation_id: str = "",
        batch_name: str = "",
        trigger_mode: str = "manual",
        status_callback=None,
    ) -> TransactionRunResult:
        with self._sap_lock:
            return self._run_transaction_serialized(
                profile,
                request,
                audit_session_id=audit_session_id,
                operation_id=operation_id,
                batch_name=batch_name,
                trigger_mode=trigger_mode,
                status_callback=status_callback,
            )

    def _run_transaction_serialized(
        self,
        profile: Profile,
        request: RunRequest,
        *,
        audit_session_id: str = "",
        operation_id: str = "",
        batch_name: str = "",
        trigger_mode: str = "manual",
        status_callback=None,
    ) -> TransactionRunResult:
        import pandas as pd
        import pythoncom
        import win32com.client

        pythoncom.CoInitialize()
        try:
            resolution = self._resolve_ready_session(win32com.client, profile)
            if not resolution.session:
                return TransactionRunResult(
                    transaction_code=request.transaction_code,
                    status="error",
                    error=(
                        f"No ready SAP session found for profile '{profile.name}'. "
                        "Open SAP and connect with that profile first."
                    ),
                )

            connection_context = resolution.connection_context
            audit_context = build_audit_context(
                connection=connection_context,
                sap_user=resolution.user or profile.username,
                audit_session_id=audit_session_id,
                operation_id=operation_id,
                transaction_code=request.transaction_code,
                batch_name=batch_name,
                trigger_mode=trigger_mode,
            )
            excel_path = None
            screenshot_path = None
            pdf_path = None
            data_frame = None
            start_time = time.time()

            try:
                with audit_scope(audit_context):
                    audit_event("transaction_start", "started")
                    _notify(
                        status_callback,
                        f"Running {request.transaction_code} in SAP...",
                        "info",
                    )
                    current_transaction = ""
                    try:
                        current_transaction = (
                            getattr(getattr(resolution.session, "Info", None), "Transaction", "")
                            or ""
                        ).strip().upper()
                    except Exception:
                        current_transaction = ""

                    reuse_existing_db02 = (
                        request.transaction_code == "DB02" and current_transaction == "DB02"
                    )

                    if reuse_existing_db02:
                        _notify(
                            status_callback,
                            "Using the currently open DB02 screen instead of restarting DB02...",
                            "info",
                        )
                    else:
                        resolution.session.StartTransaction(request.transaction_code)
                        time.sleep(1.5)

                    excel_path = run_transaction(request.transaction_code, resolution.session)
                    if excel_path and Path(excel_path).exists():
                        try:
                            data_frame = pd.read_excel(excel_path)
                        except Exception:
                            logger.debug(
                                "Failed to load Excel output for %s",
                                request.transaction_code,
                                exc_info=True,
                            )
                    if request.capture_screenshot:
                        _notify(
                            status_callback,
                            f"{request.transaction_code} exported. Capturing screenshot...",
                            "info",
                        )
                        screenshot_path = capture_sap_window(prefix=request.transaction_code)
                    if request.generate_pdf and excel_path:
                        _notify(
                            status_callback,
                            f"{request.transaction_code} exported. Generating PDF...",
                            "info",
                        )
                        pdf_path = create_report(
                            title=f"SAP {request.transaction_code} Report",
                            data=data_frame if data_frame is not None else [],
                            prefix=request.transaction_code,
                            screenshot_path=screenshot_path,
                        )
                    audit_event("transaction_end", "success")
                return TransactionRunResult(
                    transaction_code=request.transaction_code,
                    status="success",
                    excel_path=Path(excel_path) if excel_path else None,
                    screenshot_path=screenshot_path,
                    pdf_path=pdf_path,
                    data=data_frame,
                    duration_seconds=time.time() - start_time,
                )
            except Exception as exc:
                error = str(exc)
                logger.exception("Transaction %s failed", request.transaction_code)
                with audit_scope(audit_context):
                    audit_event("transaction_end", "failure", details={"error": error[:240]})
                return TransactionRunResult(
                    transaction_code=request.transaction_code,
                    status="error",
                    excel_path=Path(excel_path) if excel_path else None,
                    screenshot_path=screenshot_path,
                    pdf_path=pdf_path,
                    data=data_frame,
                    error=error,
                    duration_seconds=time.time() - start_time,
                )
        finally:
            pythoncom.CoUninitialize()

    def _resolve_ready_session(self, win32com_client: Any, profile: Profile) -> SessionResolution:
        app = get_running_application(win32com_client)
        connection_context = _build_connection_context(profile)
        if not app:
            return SessionResolution(None, "", connection_context)
        connection = sap_find_matching_connection(app, connection_context)
        if not connection:
            return SessionResolution(None, "", connection_context)
        session, user = _find_ready_session_for_user(connection, profile.username)
        if not session:
            return SessionResolution(None, "", connection_context)
        return SessionResolution(
            session,
            user,
            get_session_connection_context(session, connection_context),
        )

    def _fill_login_fields(self, session: Any, profile: Profile, password: str) -> None:
        if not wait_for_session_element(session, "wnd[0]/usr/txtRSYST-BNAME", timeout=30):
            raise RuntimeError("SAP login screen did not appear in time.")
        if profile.client:
            session.findById("wnd[0]/usr/txtRSYST-MANDT").text = profile.client
        if profile.username:
            session.findById("wnd[0]/usr/txtRSYST-BNAME").text = profile.username
        if password:
            session.findById("wnd[0]/usr/pwdRSYST-BCODE").text = password
        if profile.language:
            session.findById("wnd[0]/usr/txtRSYST-LANGU").text = profile.language
        session.findById("wnd[0]").sendVKey(0)
        try:
            if wait_for_session_element(session, "wnd[1]/usr/radMULTI_LOGON_OPT2", timeout=5):
                session.findById("wnd[1]/tbar[0]/btn[0]").press()
        except Exception:
            logger.debug("No multi-logon popup detected", exc_info=True)

    def _build_execution_context(
        self,
        profile: Profile,
        current_user: str,
        connection_context: dict,
        audit_session_id: str,
    ) -> ExecutionContext:
        return ExecutionContext(
            sap_connected=True,
            current_user=current_user,
            active_profile_id=profile.id,
            active_profile_name=profile.name,
            active_connection=SapConnection(
                id=connection_context.get("id", ""),
                name=connection_context.get("name", ""),
                sid=connection_context.get("sid", ""),
                server=connection_context.get("server", ""),
                uuid=connection_context.get("uuid", ""),
            ),
            audit_session_id=audit_session_id,
        )
