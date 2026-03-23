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


def _get_primary_landscape_file() -> Path:
    """Return the default SAP landscape file."""
    return Path(os.environ.get('APPDATA', '')) / 'SAP' / 'Common' / 'SAPUILandscape.xml'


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


def _parse_landscape_file(landscape_file: Path,
                          seen_files: Set[Path],
                          connections: List[Dict]) -> None:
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

        for service in root.iter('Service'):
            if service.get('type') != 'SAPGUI':
                continue

            name = service.get('name', '')
            sid = service.get('systemid', '')
            server = service.get('server', '')
            uuid = service.get('uuid', '')
            connections.append({
                'id': _connection_id(name, sid, uuid, server),
                'name': name,
                'sid': sid,
                'server': server,
                'uuid': uuid,
            })

        for include in root.iter('Include'):
            include_path = _include_url_to_path(include.get('url', ''))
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
        connection_id = connection.get('id', '')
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
        if conn['sid'] == sid:
            return conn
    return None


def get_connection_by_value(value: str) -> Optional[Dict]:
    """Find a SAP connection by stored id, UUID, name, or SID."""
    if not value:
        return None

    connections = load_sap_connections()
    for conn in connections:
        if value in {
            conn.get('id', ''),
            conn.get('uuid', ''),
            conn.get('name', ''),
            conn.get('sid', ''),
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


def connection_matches(connection, selected: Optional[Dict]) -> bool:
    """Match a live SAP GUI connection to a selected SAP Logon entry."""
    if not selected:
        return True

    try:
        if selected.get("name") and connection.Description == selected["name"]:
            return True
    except Exception:
        pass

    try:
        for idx in range(connection.Children.Count):
            session = connection.Children(idx)
            if selected.get("sid") and session.Info.SystemName == selected["sid"]:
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


def find_matching_session(app, selected: Optional[Dict], require_user: bool = True) -> Tuple[Optional[object], str]:
    """Find a SAP session for the selected SAP Logon entry."""
    try:
        connection_count = app.Children.Count
    except Exception:
        return None, ""

    for conn_idx in range(connection_count):
        connection = app.Children(conn_idx)
        if selected and not connection_matches(connection, selected):
            continue

        for session_idx in range(connection.Children.Count):
            session = connection.Children(session_idx)
            user = ""
            try:
                user = (session.Info.User or "").strip()
            except Exception:
                user = ""
            if user or not require_user:
                return session, user

    return None, ""


def wait_for_session_element(session, element_id: str, timeout: int = 15, poll_interval: float = 0.5) -> bool:
    """Wait for a SAP GUI element to appear in the current session."""
    start = time.time()
    while time.time() - start < timeout:
        try:
            session.findById(element_id)
            return True
        except Exception:
            time.sleep(poll_interval)
    return False


def get_session_for_connection(win32com_client, selected: Optional[Dict], require_user: bool = True) -> Tuple[Optional[object], str]:
    """Return a fresh session COM object for the selected connection in the current thread."""
    app = get_running_application(win32com_client)
    if not app:
        return None, ""
    return find_matching_session(app, selected, require_user=require_user)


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
