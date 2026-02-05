"""
SAP utility functions.
"""
import os
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import List, Dict, Optional
import logging

logger = logging.getLogger(__name__)


def load_sap_connections() -> List[Dict]:
    """
    Read SAP connections from SAP Logon configuration (SAPUILandscape.xml).
    
    Returns:
        List of connection dicts with 'name', 'sid', 'server', 'uuid'
    """
    connections = []
    
    # SAP Logon stores connections in SAPUILandscape.xml
    landscape_file = Path(
        os.environ.get('APPDATA', '')
    ) / 'SAP' / 'Common' / 'SAPUILandscape.xml'
    
    if not landscape_file.exists():
        logger.warning(f"SAP Landscape file not found: {landscape_file}")
        return connections
    
    try:
        tree = ET.parse(landscape_file)
        root = tree.getroot()
        
        # Find all Service elements (each is a SAP connection)
        for service in root.iter('Service'):
            if service.get('type') == 'SAPGUI':
                connections.append({
                    'name': service.get('name', ''),
                    'sid': service.get('systemid', ''),
                    'server': service.get('server', ''),
                    'uuid': service.get('uuid', '')
                })
        
        logger.info(f"Loaded {len(connections)} SAP connections")
        
    except ET.ParseError as e:
        logger.error(f"Error parsing SAP Landscape XML: {e}")
    except Exception as e:
        logger.error(f"Error reading SAP connections: {e}")
    
    return connections


def get_connection_by_sid(sid: str) -> Optional[Dict]:
    """Get connection details by SID."""
    connections = load_sap_connections()
    for conn in connections:
        if conn['sid'] == sid:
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
