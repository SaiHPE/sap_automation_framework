"""
Application state management for the GUI.
Centralized state object passed to all views.
"""
from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional, Callable
from pathlib import Path
import logging

logger = logging.getLogger(__name__)


@dataclass
class AppState:
    """
    Centralized application state.
    Passed to all GUI views for shared access.
    """
    
    # SAP Connection
    session: Any = None  # win32com SAP session object
    sap_connected: bool = False
    current_user: str = ""
    
    # Profiles (loaded on init)
    profiles: List[Dict] = field(default_factory=list)
    sap_connections: List[Dict] = field(default_factory=list)
    
    # History
    history: List[Dict] = field(default_factory=list)
    
    # UI References (set by app) - using _page to avoid conflicts
    _app_page: Any = None
    status_text: Any = None
    progress_bar: Any = None
    
    # Callbacks for cross-view updates
    _on_connect_callbacks: List[Callable] = field(default_factory=list)
    _on_history_update_callbacks: List[Callable] = field(default_factory=list)
    
    def set_page(self, page):
        """Set the page reference."""
        self._app_page = page
    
    def on_connect(self, callback: Callable):
        """Register callback for connection state changes."""
        self._on_connect_callbacks.append(callback)
    
    def on_history_update(self, callback: Callable):
        """Register callback for history updates."""
        self._on_history_update_callbacks.append(callback)
    
    def notify_connect(self):
        """Notify all registered callbacks of connection change."""
        for cb in self._on_connect_callbacks:
            try:
                cb()
            except Exception as e:
                logger.error(f"Connect callback error: {e}")
    
    def notify_history_update(self):
        """Notify all registered callbacks of history change."""
        for cb in self._on_history_update_callbacks:
            try:
                cb()
            except Exception as e:
                logger.error(f"History callback error: {e}")
    
    def set_status(self, message: str, color: str = None):
        """Update status text if available."""
        if self.status_text:
            self.status_text.value = message
            if color:
                self.status_text.color = color
            if self._app_page:
                self._app_page.update()
    
    def show_progress(self, visible: bool = True):
        """Show or hide progress bar."""
        if self.progress_bar:
            self.progress_bar.visible = visible
            if self._app_page:
                self._app_page.update()


def create_initial_state() -> AppState:
    """
    Create and initialize app state with loaded config.
    """
    from src.config.profiles import load_profiles
    from src.config.loader import load_json, get_config_path
    from src.core.sap_utils import load_sap_connections
    
    state = AppState()
    
    # Load profiles
    profiles = load_profiles()
    state.profiles = [p.to_dict() for p in profiles]
    
    # Load SAP connections from SAP Logon
    state.sap_connections = load_sap_connections()
    
    # Load history
    history_file = get_config_path("execution_history.json")
    state.history = load_json(history_file, [])
    
    logger.info(f"State initialized: {len(state.profiles)} profiles, "
                f"{len(state.sap_connections)} SAP connections, "
                f"{len(state.history)} history entries")
    
    return state
