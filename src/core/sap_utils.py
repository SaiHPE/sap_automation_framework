"""
SAP utility functions.
"""

import os
import subprocess
import time
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Dict, List, Optional, Set, Tuple
from urllib.parse import unquote, urlparse
import logging

logger = logging.getLogger(__name__)


def _normalize_token(value: Optional[str]) -> str:
    """Return a normalized string token for relaxed comparisons."""
    return (value or "").strip().casefold()


def _safe_getattr(obj, attr: str, default=None):
    """Read a COM attribute without raising."""
    try:
        return getattr(obj, attr)
    except Exception:
        return default


def _child_count(obj) -> int:
    """Return a COM object's child count or zero when unavailable."""
    try:
        return int(obj.Children.Count)
    except Exception:
        return 0


def _get_primary_landscape_file() -> Path:
    """Return the default SAP landscape file."""
    return Path(os.environ.get("APPDATA", "")) / "SAP" / "Common" / "SAPUILandscape.xml"


def _include_url_to_path(include_url: str) -> Optional[Path]:
    """Convert SAP landscape include URLs to a local filesystem path."""
    if not include_url:
        return None

    parsed = urlparse(include_url)
    if parsed.scheme and parsed.scheme.lower() != "file":
        logger.debug(f"Skipping unsupported SAP landscape include: {include_url}")
        return None

    raw_path = unquote(parsed.path or include_url)
    if parsed.netloc:
        raw_path = f"//{parsed.netloc}{raw_path}"
    elif raw_path.startswith("/") and len(raw_path) > 2 and raw_path[2] == ":":
        raw_path = raw_path[1:]

    return Path(raw_path)


def _connection_id(name: str, sid: str, uuid: str, server: str) -> str:
    """Build a stable identifier for a SAP Logon entry."""
    return uuid or name or sid or server


def _parse_landscape_file(
    landscape_file: Path, seen_files: Set[Path], connections: List[Dict]
) -> None:
    """Parse a SAP landscape file and any nested includes."""
    if not landscape_file.exists():
        logger.debug(f"SAP landscape include not found: {landscape_file}")
        return

    resolved_file = landscape_file.resolve()
    if resolved_file in seen_files:
        return
    seen_files.add(resolved_file)

    try:
        tree = ET.parse(resolved_file)
        root = tree.getroot()

        for service in root.iter("Service"):
            if service.get("type") != "SAPGUI":
                continue

            name = service.get("name", "")
            sid = service.get("systemid", "")
            server = service.get("server", "")
            uuid = service.get("uuid", "")
            connections.append(
                {
                    "id": _connection_id(name, sid, uuid, server),
                    "name": name,
                    "sid": sid,
                    "server": server,
                    "uuid": uuid,
                }
            )

        for include in root.iter("Include"):
            include_path = _include_url_to_path(include.get("url", ""))
            if include_path:
                _parse_landscape_file(include_path, seen_files, connections)

    except ET.ParseError as e:
        logger.error(f"Error parsing SAP landscape XML '{resolved_file}': {e}")
    except Exception as e:
        logger.error(f"Error reading SAP landscape '{resolved_file}': {e}")


def load_sap_connections() -> List[Dict]:
    """
    Read SAP connections from SAP Logon configuration files.

    Returns:
        List of connection dicts with 'id', 'name', 'sid', 'server', 'uuid'
    """
    landscape_file = _get_primary_landscape_file()
    if not landscape_file.exists():
        logger.warning(f"SAP Landscape file not found: {landscape_file}")
        return []

    raw_connections: List[Dict] = []
    _parse_landscape_file(landscape_file, set(), raw_connections)

    deduped_connections: List[Dict] = []
    seen_ids = set()
    for connection in raw_connections:
        connection_id = connection.get("id", "")
        if not connection_id or connection_id in seen_ids:
            continue
        seen_ids.add(connection_id)
        deduped_connections.append(connection)

    logger.info(f"Loaded {len(deduped_connections)} SAP connections")
    return deduped_connections


def get_connection_by_sid(sid: str) -> Optional[Dict]:
    """Get connection details by SID."""
    connections = load_sap_connections()
    for conn in connections:
        if conn["sid"] == sid:
            return conn
    return None


def get_connection_by_value(value: str) -> Optional[Dict]:
    """Find a SAP connection by stored id, UUID, name, or SID."""
    if not value:
        return None

    connections = load_sap_connections()
    for conn in connections:
        if value in {
            conn.get("id", ""),
            conn.get("uuid", ""),
            conn.get("name", ""),
            conn.get("sid", ""),
        }:
            return conn
    return None


def get_sapshcut_path() -> Optional[Path]:
    """Get path to sapshcut.exe for launching SAP."""
    common_paths = [
        Path(r"C:\Program Files\SAP\FrontEnd\SAPGUI\sapshcut.exe"),
        Path(r"C:\Program Files (x86)\SAP\FrontEnd\SAPgui\sapshcut.exe"),
    ]

    for path in common_paths:
        if path.exists():
            return path

    return None


def get_scripting_engine(sap_object):
    """Return a SAP GUI scripting engine from ROT/control objects."""
    engine = getattr(sap_object, "GetScriptingEngine", None)
    if engine is None:
        return None
    if hasattr(engine, "Children"):
        return engine
    if callable(engine):
        return engine()
    return engine


def get_running_application(win32com_client):
    """Return the active SAP GUI scripting engine if SAP is already running."""
    try:
        sap_gui = win32com_client.GetObject("SAPGUI")
        return get_scripting_engine(sap_gui)
    except Exception:
        return None


def launch_sap_logon() -> bool:
    """Launch SAP Logon from common install paths or PATH."""
    potential_paths = [
        Path(r"C:\Program Files\SAP\FrontEnd\SAPgui\saplogon.exe"),
        Path(r"C:\Program Files (x86)\SAP\FrontEnd\SAPgui\saplogon.exe"),
    ]

    for path in potential_paths:
        if path.exists():
            try:
                subprocess.Popen([str(path)], shell=False)
                return True
            except Exception:
                logger.debug("Failed to launch SAP Logon from %s", path, exc_info=True)

    try:
        subprocess.Popen(["saplogon.exe"], shell=False)
        return True
    except Exception:
        logger.debug("Failed to launch saplogon.exe from PATH", exc_info=True)
        return False


def ensure_running_application(win32com_client, startup_timeout: int = 30):
    """Return the SAP GUI scripting engine, launching SAP Logon if needed."""
    app = get_running_application(win32com_client)
    if app:
        return app

    if not launch_sap_logon():
        return None

    for _ in range(startup_timeout):
        time.sleep(1)
        app = get_running_application(win32com_client)
        if app:
            return app
    return None


def _connection_string_matches(connection_string: str, server: str) -> bool:
    """Match a SAP connection string against a configured host:port entry."""
    normalized_connection = _normalize_token(connection_string)
    normalized_server = _normalize_token(server)
    if not normalized_connection or not normalized_server:
        return False

    if normalized_server in normalized_connection:
        return True

    if ":" not in normalized_server:
        return False

    host, port = [part.strip() for part in normalized_server.split(":", 1)]
    return bool(
        host
        and port
        and f"/h/{host}" in normalized_connection
        and f"/s/{port}" in normalized_connection
    )


def connection_is_disabled_by_server(connection) -> bool:
    """Return whether SAP reports scripting disabled for this connection."""
    return bool(_safe_getattr(connection, "DisabledByServer", False))


def session_is_login_screen(session) -> bool:
    """Return True when the session is still showing the SAP login screen."""
    if not session:
        return False

    login_elements = (
        "wnd[0]/usr/txtRSYST-BNAME",
        "wnd[0]/usr/pwdRSYST-BCODE",
        "wnd[0]/usr/txtRSYST-MANDT",
    )
    for element_id in login_elements:
        try:
            session.findById(element_id)
            return True
        except Exception:
            continue
    return False


def session_is_ready(session) -> bool:
    """Return True when the session has a main window and is past the login screen."""
    if not session:
        return False
    try:
        session.findById("wnd[0]")
    except Exception:
        return False
    return not session_is_login_screen(session)


def describe_connection(connection) -> Dict:
    """Return safe diagnostics for a live SAP connection."""
    session_count = _child_count(connection)
    sessions = []
    for session_idx in range(session_count):
        session = connection.Children(session_idx)
        sessions.append(
            {
                "index": session_idx,
                "user": (_safe_getattr(_safe_getattr(session, "Info"), "User", "") or "").strip(),
                "system_name": (
                    _safe_getattr(_safe_getattr(session, "Info"), "SystemName", "") or ""
                ).strip(),
                "transaction": (
                    _safe_getattr(_safe_getattr(session, "Info"), "Transaction", "") or ""
                ).strip(),
                "ready": session_is_ready(session),
                "login_screen": session_is_login_screen(session),
            }
        )

    return {
        "description": (_safe_getattr(connection, "Description", "") or "").strip(),
        "connection_string": (_safe_getattr(connection, "ConnectionString", "") or "").strip(),
        "disabled_by_server": connection_is_disabled_by_server(connection),
        "session_count": session_count,
        "sessions": sessions,
    }


def describe_application(app) -> List[Dict]:
    """Return safe diagnostics for the current SAP scripting application."""
    diagnostics = []
    for conn_idx in range(_child_count(app)):
        try:
            connection = app.Children(conn_idx)
            diagnostic = describe_connection(connection)
            diagnostic["index"] = conn_idx
            diagnostics.append(diagnostic)
        except Exception:
            logger.debug("Failed to inspect SAP connection %s", conn_idx, exc_info=True)
    return diagnostics


def connection_matches(connection, selected: Optional[Dict]) -> bool:
    """Match a live SAP GUI connection to a selected SAP Logon entry."""
    if not selected:
        return True

    selected_name = _normalize_token(selected.get("name"))
    selected_sid = _normalize_token(selected.get("sid"))
    selected_server = selected.get("server", "")

    try:
        description = _normalize_token(_safe_getattr(connection, "Description", ""))
        if selected_name and description == selected_name:
            return True
        if selected_name and description and selected_name in description:
            return True
    except Exception:
        pass

    try:
        if _connection_string_matches(
            _safe_getattr(connection, "ConnectionString", "") or "", selected_server
        ):
            return True
    except Exception:
        pass

    try:
        for idx in range(_child_count(connection)):
            session = connection.Children(idx)
            system_name = _normalize_token(
                _safe_getattr(_safe_getattr(session, "Info"), "SystemName", "")
            )
            if selected_sid and system_name == selected_sid:
                return True
    except Exception:
        pass

    return False


def find_matching_connection(app, selected: Optional[Dict]):
    """Find a live SAP GUI connection for the selected SAP Logon entry."""
    try:
        connection_count = app.Children.Count
    except Exception:
        return None

    for conn_idx in range(connection_count):
        connection = app.Children(conn_idx)
        if connection_matches(connection, selected):
            return connection
    return None


def find_session_in_connection(
    connection,
    require_user: bool = True,
    allow_ready_session_without_user: bool = False,
) -> Tuple[Optional[object], str]:
    """Find a SAP session directly inside a known connection."""
    for session_idx in range(_child_count(connection)):
        session = connection.Children(session_idx)
        user = ""
        try:
            user = (_safe_getattr(_safe_getattr(session, "Info"), "User", "") or "").strip()
        except Exception:
            user = ""

        if user or not require_user:
            return session, user

        if allow_ready_session_without_user and session_is_ready(session):
            return session, user

    return None, ""


def find_matching_session(
    app,
    selected: Optional[Dict],
    require_user: bool = True,
    allow_ready_session_without_user: bool = False,
) -> Tuple[Optional[object], str]:
    """Find a SAP session for the selected SAP Logon entry."""
    try:
        connection_count = app.Children.Count
    except Exception:
        return None, ""

    for conn_idx in range(connection_count):
        connection = app.Children(conn_idx)
        if selected and not connection_matches(connection, selected):
            continue

        session, user = find_session_in_connection(
            connection,
            require_user=require_user,
            allow_ready_session_without_user=allow_ready_session_without_user,
        )
        if session:
            return session, user

    return None, ""


def wait_for_session_element(
    session, element_id: str, timeout: int = 15, poll_interval: float = 0.5
) -> bool:
    """Wait for a SAP GUI element to appear in the current session."""
    start = time.time()
    while time.time() - start < timeout:
        try:
            session.findById(element_id)
            return True
        except Exception:
            time.sleep(poll_interval)
    return False


def get_session_for_connection(
    win32com_client,
    selected: Optional[Dict],
    require_user: bool = True,
    allow_ready_session_without_user: bool = False,
) -> Tuple[Optional[object], str]:
    """Return a fresh session COM object for the selected connection in the current thread."""
    app = get_running_application(win32com_client)
    if not app:
        return None, ""
    return find_matching_session(
        app,
        selected,
        require_user=require_user,
        allow_ready_session_without_user=allow_ready_session_without_user,
    )


def get_first_session(win32com_client):
    """Return the first available SAP GUI session."""
    app = get_running_application(win32com_client)
    if not app:
        return None
    try:
        for conn_idx in range(app.Children.Count):
            connection = app.Children(conn_idx)
            for session_idx in range(connection.Children.Count):
                return connection.Children(session_idx)
    except Exception:
        logger.debug("Failed to read SAP GUI sessions", exc_info=True)
    return None


def get_session_connection_context(session, selected: Optional[Dict] = None) -> Dict:
    """Resolve the best available connection metadata for a live SAP session."""
    if selected:
        return dict(selected)

    if not session:
        return {}

    info = _safe_getattr(session, "Info")
    parent = _safe_getattr(session, "Parent")

    system_name = (_safe_getattr(info, "SystemName", "") or "").strip()
    description = (_safe_getattr(parent, "Description", "") or "").strip()
    connection_string = (_safe_getattr(parent, "ConnectionString", "") or "").strip()

    connection = None
    if system_name:
        connection = get_connection_by_sid(system_name)
    if not connection and description:
        connection = get_connection_by_value(description)

    if connection:
        return dict(connection)

    fallback_id = description or system_name or connection_string
    return {
        "id": fallback_id,
        "name": description or system_name or "SAP system",
        "sid": system_name,
        "server": connection_string,
        "uuid": "",
    }
