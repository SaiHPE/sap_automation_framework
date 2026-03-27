"""
Connection view - SAP connection management section.
"""

import logging
import threading
import time
from typing import Dict, Optional

import flet as ft

from src.config.profiles import Profile, add_or_update_profile, delete_profile, load_profiles
from src.core.credentials import (
    AUTH_MODE_MANUAL,
    AUTH_MODE_SSO,
    AUTH_MODE_STORED,
    build_credential_ref,
    delete_password,
    get_password,
    store_password,
)
from src.core.sap_utils import (
    connection_is_disabled_by_server,
    describe_application,
    ensure_running_application,
    find_matching_connection as sap_find_matching_connection,
    find_session_in_connection as sap_find_session_in_connection,
    find_matching_session as sap_find_matching_session,
    get_running_application,
    wait_for_session_element,
)
from src.gui import hpe_colors as hpe
from src.gui.components.common import (
    InlineStatus,
    apply_panel_style,
    build_action_content,
    build_section_header,
    set_action_button_busy,
    show_confirm_dialog,
)
from src.gui.layout import DESKTOP_BREAKPOINTS
from src.utils.audit import audit_event, build_audit_context, create_audit_session_id
from src.utils.constants import SAP_CONNECT_TIMEOUT

logger = logging.getLogger(__name__)


class ConnectionView(ft.Container):
    """SAP Connection section with secure profile management."""

    def __init__(self, app_page: ft.Page, state):
        super().__init__()
        self._page = app_page
        self.state = state
        self._loaded_profile: Optional[Dict] = None
        self._build()

    def _build(self):
        """Build the connection view UI."""
        self.profile_dropdown = ft.Dropdown(
            label="Profile",
            options=[],
            on_select=self._on_profile_select,
            expand=True,
        )

        self.system_dropdown = ft.Dropdown(
            label="SAP System",
            options=[
                ft.dropdown.Option(
                    key=connection["id"], text=f"{connection['name']} ({connection['sid']})"
                )
                for connection in self.state.sap_connections
            ],
            on_select=self._on_system_select,
            expand=True,
        )

        if self.state.sap_connections:
            self.system_dropdown.value = self.state.sap_connections[0]["id"]

        self.client_field = ft.TextField(label="Client", value="100")
        self.language_field = ft.TextField(label="Language", value="EN")
        self.user_field = ft.TextField(label="Username", value="")
        self.password_field = ft.TextField(
            label="Password (session only)",
            password=True,
            can_reveal_password=True,
        )

        self.auth_mode_dropdown = ft.Dropdown(
            label="Auth Mode",
            options=self._auth_mode_options(),
            value=AUTH_MODE_MANUAL,
            on_select=self._on_auth_mode_change,
        )

        self.save_profile_btn = ft.OutlinedButton(
            "Save Profile",
            icon=ft.Icons.SAVE_OUTLINED,
            on_click=self._on_save_profile,
        )
        self.delete_profile_btn = ft.TextButton(
            "Delete Profile",
            icon=ft.Icons.DELETE_OUTLINE,
            on_click=self._on_delete_profile,
            visible=False,
        )

        self.connect_btn = ft.ElevatedButton(
            content=build_action_content(ft.Icons.LINK, "Connect"),
            on_click=self._on_connect_click,
            style=ft.ButtonStyle(
                bgcolor=hpe.HPE_GREEN,
                color=hpe.WHITE,
                padding=ft.Padding.symmetric(horizontal=20, vertical=16),
                shape=ft.RoundedRectangleBorder(radius=12),
            ),
        )

        self.indicator_icon = ft.Icon(ft.Icons.CIRCLE, color=hpe.ERROR, size=12)
        self.indicator_text = ft.Text("Disconnected", size=12, color=hpe.TEXT_SECONDARY)
        self.connection_indicator = ft.Container(
            content=ft.Row(
                [self.indicator_icon, self.indicator_text],
                spacing=8,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
            ),
            padding=ft.Padding.symmetric(horizontal=12, vertical=10),
            border_radius=999,
        )

        self.system_hint = ft.Text(
            "Choose an SAP Logon entry to continue.",
            size=12,
            color=hpe.TEXT_SECONDARY,
            max_lines=2,
            overflow=ft.TextOverflow.ELLIPSIS,
        )
        self.credential_status = ft.Text(
            self._credential_status_text(),
            size=12,
            color=hpe.TEXT_SECONDARY,
        )
        self.inline_status = InlineStatus("Select a profile or create a new one.", "neutral")

        self._refresh_profile_options()
        if self.state.profiles:
            self.profile_dropdown.value = self.state.profiles[0]["name"]
            self._load_profile_data(self.state.profiles[0])
        else:
            self._apply_auth_mode_ui()
            self._refresh_selected_system_summary()

        form_grid = ft.ResponsiveRow(
            controls=[
                ft.Container(content=self.profile_dropdown, col={"sm": 12, "md": 4, "lg": 4}),
                ft.Container(content=self.system_dropdown, col={"sm": 12, "md": 4, "lg": 4}),
                ft.Container(content=self.client_field, col={"sm": 6, "md": 2, "lg": 2}),
                ft.Container(content=self.language_field, col={"sm": 6, "md": 2, "lg": 2}),
                ft.Container(content=self.user_field, col={"sm": 12, "md": 4, "lg": 4}),
                ft.Container(content=self.password_field, col={"sm": 12, "md": 4, "lg": 4}),
                ft.Container(content=self.auth_mode_dropdown, col={"sm": 12, "md": 4, "lg": 4}),
            ],
            columns=12,
            breakpoints=DESKTOP_BREAKPOINTS,
            spacing=14,
            run_spacing=14,
        )

        action_row = ft.ResponsiveRow(
            controls=[
                ft.Container(
                    content=ft.Row(
                        [self.save_profile_btn, self.delete_profile_btn],
                        spacing=10,
                        wrap=True,
                    ),
                    col={"sm": 12, "md": 7, "lg": 7},
                ),
                ft.Container(
                    content=ft.Row(
                        [self.connect_btn],
                        alignment=ft.MainAxisAlignment.END,
                    ),
                    col={"sm": 12, "md": 5, "lg": 5},
                ),
            ],
            columns=12,
            breakpoints=DESKTOP_BREAKPOINTS,
            spacing=12,
            run_spacing=10,
        )

        self.content = ft.Column(
            [
                build_section_header(
                    "SAP Connection",
                    "Manage saved profiles and attach to an existing or newly opened SAP Logon connection.",
                    actions=[self.connection_indicator],
                ),
                self.system_hint,
                form_grid,
                action_row,
                self.credential_status,
                self.inline_status,
            ],
            spacing=14,
            tight=True,
        )

        apply_panel_style(self)
        self._update_indicator(False)

    def _set_local_status(self, message: str, color: str, tone: str):
        """Update local and footer status together."""
        self.inline_status.set_state(message, tone)
        self.state.set_status(message, color)

    def _auth_mode_options(self):
        """Return supported auth-mode dropdown options."""
        options = [
            ft.dropdown.Option(key=AUTH_MODE_MANUAL, text="Manual"),
            ft.dropdown.Option(key=AUTH_MODE_SSO, text="SSO / SAP Login"),
        ]
        if self.state.keyring_status.get("available"):
            options.insert(1, ft.dropdown.Option(key=AUTH_MODE_STORED, text="Stored Credential"))
        return options

    def _refresh_profile_options(self):
        """Refresh the profile dropdown from state."""
        self.profile_dropdown.options = [
            ft.dropdown.Option(key=profile["name"], text=profile["name"])
            for profile in self.state.profiles
        ]

    def _profile_by_name(self, name: str) -> Optional[Dict]:
        """Return a saved profile by name."""
        for profile in self.state.profiles:
            if profile["name"] == name:
                return profile
        return None

    def _get_connection_by_value(self, value: Optional[str]) -> Optional[Dict]:
        """Resolve a SAP connection from a saved id, UUID, name, or SID."""
        if not value:
            return None

        for connection in self.state.sap_connections:
            if value in {
                connection.get("id", ""),
                connection.get("uuid", ""),
                connection.get("name", ""),
                connection.get("sid", ""),
            }:
                return connection
        return None

    def _get_selected_connection(self) -> Optional[Dict]:
        """Return the SAP Logon entry currently selected in the UI."""
        return self._get_connection_by_value(self.system_dropdown.value)

    def _find_matching_connection(self, app, selected: Dict):
        """Find a live SAP GUI connection for the selected SAP Logon entry."""
        return sap_find_matching_connection(app, selected)

    def _find_matching_session(self, app, selected: Dict, require_user: bool = True):
        """Find a SAP session for the selected SAP Logon entry."""
        return sap_find_matching_session(
            app,
            selected,
            require_user=require_user,
            allow_ready_session_without_user=True,
        )

    def _find_session_in_connection(self, connection, require_user: bool = True):
        """Find a session directly in a known SAP GUI connection."""
        return sap_find_session_in_connection(
            connection,
            require_user=require_user,
            allow_ready_session_without_user=True,
        )

    def _refresh_selected_system_summary(self):
        """Update the selected-system helper text."""
        connection = self._get_selected_connection()
        if not connection:
            self.system_hint.value = "Choose an SAP Logon entry to continue."
            return
        server = connection.get("server", "Unknown server")
        sid = connection.get("sid", "")
        self.system_hint.value = (
            f"Selected system: {connection['name']}  |  SID: {sid}  |  Host: {server}"
        )

    def _resolved_user_label(self, user: str = "") -> str:
        """Return the best available user label for status and audits."""
        return (user or self.user_field.value or self.state.current_user or "SAP user").strip()

    def _log_sap_diagnostics(self, app, selected_connection: Dict, context: str):
        """Emit a safe snapshot of SAP COM state for debugging connection issues."""
        try:
            diagnostics = describe_application(app) if app else []
            logger.warning(
                "SAP diagnostics (%s) for %s: %s",
                context,
                selected_connection.get("name", "unknown"),
                diagnostics,
            )
        except Exception:
            logger.debug("Failed to collect SAP diagnostics during %s", context, exc_info=True)

    def _attach_session(self, session, user: str, selected_connection: Dict, audit_session_id: str):
        """Store the SAP session in shared state and update UI."""
        resolved_user = self._resolved_user_label(user)
        self.state.session = None
        self.state.sap_connected = True
        self.state.current_user = resolved_user
        self.state.active_connection = dict(selected_connection or {})
        self.state.audit_session_id = audit_session_id or create_audit_session_id()
        self._update_indicator(True, resolved_user)
        self._set_local_status(
            f"Connected to {selected_connection['name']} as {resolved_user}",
            hpe.HPE_GREEN,
            "success",
        )
        self.state.show_progress(False)
        self.state.notify_connect()
        audit_event(
            "sap_connect_end",
            "success",
            **build_audit_context(
                connection=selected_connection,
                sap_user=resolved_user,
                audit_session_id=self.state.audit_session_id,
                trigger_mode="manual",
            ).to_payload(),
        )
        self._page.update()

    def _clear_connection_state(self):
        """Clear any attached SAP state after a failed or partial connect."""
        self.state.session = None
        self.state.sap_connected = False
        self.state.current_user = ""
        self.state.active_connection = {}
        self.state.audit_session_id = ""
        self.state.notify_connect()

    def _wait_for_connection_session(self, connection, timeout: int = 30):
        """Wait for a new SAP session window to become available on a connection."""
        start = time.time()
        while time.time() - start < timeout:
            try:
                if connection and connection.Children.Count > 0:
                    session = connection.Children(0)
                    session.findById("wnd[0]")
                    return session
            except Exception:
                pass
            time.sleep(0.5)
        return None

    def _fill_login_fields(
        self, session, client: str, username: str, password: str, language: str
    ) -> bool:
        """Populate the SAP login screen when those fields are present."""
        if not session:
            return False

        if not wait_for_session_element(session, "wnd[0]/usr/txtRSYST-BNAME", timeout=30):
            return False

        if client:
            session.findById("wnd[0]/usr/txtRSYST-MANDT").text = client
        if username:
            session.findById("wnd[0]/usr/txtRSYST-BNAME").text = username
        if password:
            session.findById("wnd[0]/usr/pwdRSYST-BCODE").text = password
        if language:
            session.findById("wnd[0]/usr/txtRSYST-LANGU").text = language

        session.findById("wnd[0]").sendVKey(0)

        try:
            if wait_for_session_element(session, "wnd[1]/usr/radMULTI_LOGON_OPT2", timeout=5):
                session.findById("wnd[1]/tbar[0]/btn[0]").press()
        except Exception:
            logger.debug("No multi-logon popup detected", exc_info=True)

        return True

    def _selected_auth_mode(self) -> str:
        """Return the currently selected auth mode."""
        value = self.auth_mode_dropdown.value or AUTH_MODE_MANUAL
        if value == AUTH_MODE_STORED and not self.state.keyring_status.get("available"):
            return AUTH_MODE_MANUAL
        return value

    def _current_profile_name(self) -> str:
        """Return the active profile name or a generated fallback."""
        selected_connection = self._get_selected_connection()
        if self._loaded_profile:
            return self._loaded_profile.get("name", "")
        connection_label = (
            (selected_connection or {}).get("name")
            or (selected_connection or {}).get("sid")
            or "Profile"
        )
        user = (self.user_field.value or "").strip()
        return f"{connection_label}_{user}" if user else connection_label

    def _current_credential_ref(self) -> str:
        """Return the active credential ref."""
        if self._loaded_profile and self._loaded_profile.get("credential_ref"):
            return self._loaded_profile["credential_ref"]
        return build_credential_ref(self._current_profile_name())

    def _stored_credential_exists(self, profile: Optional[Dict] = None) -> bool:
        """Return whether the active or provided profile has a saved credential."""
        profile_data = profile or self._loaded_profile or {}
        credential_ref = (
            profile_data.get("credential_ref")
            or build_credential_ref(profile_data.get("name", self._current_profile_name()))
        ).strip()
        if not credential_ref or not self.state.keyring_status.get("available"):
            return False
        try:
            return bool(get_password(credential_ref))
        except Exception:
            logger.debug("Failed to probe Windows Credential Manager", exc_info=True)
            return False

    def _credential_status_text(self) -> str:
        """Return the current credential status helper text."""
        auth_mode = self._selected_auth_mode()
        if auth_mode == AUTH_MODE_STORED:
            if not self.state.keyring_status.get("available"):
                reason = self.state.keyring_status.get("reason", "Keyring unavailable")
                return f"Stored credentials disabled: {reason}"
            if self._stored_credential_exists():
                return (
                    "Stored password is ready in Windows Credential Manager. "
                    "Leave the field blank to keep it."
                )
            if self._loaded_profile:
                return (
                    "No stored password was found for this profile. "
                    "Enter a password and save to restore it."
                )
            return "Password will be stored securely in Windows Credential Manager when you save."
        if auth_mode == AUTH_MODE_SSO:
            return "SSO/SAP login mode does not persist secrets."
        return "Manual mode never saves the password to disk."

    def _apply_auth_mode_ui(self):
        """Adjust the password UI for the selected auth mode."""
        auth_mode = self._selected_auth_mode()
        self.password_field.visible = auth_mode != AUTH_MODE_SSO
        self.password_field.disabled = auth_mode == AUTH_MODE_SSO
        self.password_field.hint_text = None
        if auth_mode == AUTH_MODE_STORED:
            self.password_field.label = "Password (stored securely)"
            if self._stored_credential_exists():
                self.password_field.hint_text = (
                    "Stored password ready. Enter a new password only if you want to replace it."
                )
            else:
                self.password_field.hint_text = "Enter a password to store securely."
        elif auth_mode == AUTH_MODE_SSO:
            self.password_field.label = "Password (not used in SSO)"
            self.password_field.value = ""
        else:
            self.password_field.label = "Password (session only)"
        self.credential_status.value = self._credential_status_text()

    def _set_connect_button_busy(self, busy: bool):
        """Apply immediate visual feedback to the connect action."""
        set_action_button_busy(
            self.connect_btn,
            busy=busy,
            icon=ft.Icons.LINK,
            label="Connect",
            busy_label="Connecting...",
        )

    def _update_profiles_state(self):
        """Reload profiles into shared state and refresh the dropdown."""
        profiles = load_profiles()
        self.state.profiles = [profile.to_dict() for profile in profiles]
        self._refresh_profile_options()
        self.state.notify_profiles_update()

    def _connect_worker(self, selected_connection: Dict):
        """Open the selected SAP connection without blocking the Flet UI thread."""
        import pythoncom

        pythoncom.CoInitialize()
        try:
            import win32com.client

            connect_audit_session_id = create_audit_session_id()
            app = get_running_application(win32com.client)
            matching_connection = None
            if app:
                session, user = self._find_matching_session(
                    app, selected_connection, require_user=True
                )
                if session and user:
                    self._attach_session(
                        session, user, selected_connection, connect_audit_session_id
                    )
                    return
                matching_connection = self._find_matching_connection(app, selected_connection)

            auth_mode = self._selected_auth_mode()
            client = (self.client_field.value or "").strip()
            username = (self.user_field.value or "").strip()
            language = (self.language_field.value or "EN").strip() or "EN"
            password = ""

            if auth_mode == AUTH_MODE_STORED:
                if not self.state.keyring_status.get("available"):
                    reason = self.state.keyring_status.get("reason", "Keyring unavailable")
                    self._set_local_status(
                        f"Stored credentials unavailable: {reason}", hpe.ERROR, "error"
                    )
                    self._clear_connection_state()
                    self._update_indicator(False)
                    audit_event(
                        "sap_connect_end",
                        "failure",
                        **build_audit_context(
                            connection=selected_connection,
                            sap_user=username,
                            audit_session_id=connect_audit_session_id,
                            trigger_mode="manual",
                        ).to_payload(),
                        details={"reason": reason},
                    )
                    return

                password = get_password(self._current_credential_ref()) or ""
                if not password:
                    self._set_local_status(
                        "No stored credential found for this profile", hpe.ERROR, "error"
                    )
                    self._clear_connection_state()
                    self._update_indicator(False)
                    audit_event(
                        "sap_connect_end",
                        "failure",
                        **build_audit_context(
                            connection=selected_connection,
                            sap_user=username,
                            audit_session_id=connect_audit_session_id,
                            trigger_mode="manual",
                        ).to_payload(),
                        details={"reason": "no_stored_credential"},
                    )
                    return
                self._set_local_status(
                    f"Using stored credential for {username or 'selected user'}...",
                    hpe.CYAN,
                    "info",
                )
                self._page.update()
            elif auth_mode == AUTH_MODE_MANUAL:
                password = self.password_field.value or ""

            should_fill_login = auth_mode in {AUTH_MODE_MANUAL, AUTH_MODE_STORED} and bool(
                client or username or password
            )

            audit_event(
                "sap_connect_start",
                "started",
                **build_audit_context(
                    connection=selected_connection,
                    sap_user=username,
                    audit_session_id=connect_audit_session_id,
                    trigger_mode="manual",
                ).to_payload(),
            )

            app = app or ensure_running_application(win32com.client)
            if not app:
                self._set_local_status(
                    "Could not attach to SAP GUI. Ensure SAP Logon is installed and available.",
                    hpe.ERROR,
                    "error",
                )
                self._clear_connection_state()
                self._update_indicator(False)
                audit_event(
                    "sap_connect_end",
                    "failure",
                    **build_audit_context(
                        connection=selected_connection,
                        sap_user=username,
                        audit_session_id=connect_audit_session_id,
                        trigger_mode="manual",
                    ).to_payload(),
                    details={"reason": "sap_gui_unavailable"},
                )
                return

            matching_connection = matching_connection or self._find_matching_connection(
                app, selected_connection
            )
            if not matching_connection:
                try:
                    matching_connection = app.OpenConnection(selected_connection["name"], True)
                except Exception as ex:
                    self._set_local_status(
                        f"SAP connection failed: {str(ex)[:120]}", hpe.ERROR, "error"
                    )
                    self._clear_connection_state()
                    self._update_indicator(False)
                    audit_event(
                        "sap_connect_end",
                        "failure",
                        **build_audit_context(
                            connection=selected_connection,
                            sap_user=username,
                            audit_session_id=connect_audit_session_id,
                            trigger_mode="manual",
                        ).to_payload(),
                        details={"error": str(ex)[:240]},
                    )
                    return

                self._set_local_status(
                    f"SAP opened for {selected_connection['name']}... waiting for login...",
                    hpe.CYAN,
                    "info",
                )
                self._page.update()
            else:
                self._set_local_status(
                    f"SAP login is already open for {selected_connection['name']}... waiting for login...",
                    hpe.CYAN,
                    "info",
                )
                self._page.update()

            login_session = None
            if should_fill_login:
                login_session = self._wait_for_connection_session(matching_connection, timeout=30)
                if not login_session:
                    logger.warning(
                        "SAP login session was not detected in time for %s before credential fill",
                        selected_connection["name"],
                    )

            if should_fill_login and login_session:
                try:
                    filled = self._fill_login_fields(
                        login_session, client, username, password, language
                    )
                    if filled:
                        self._set_local_status(
                            f"Submitted SAP credentials for {selected_connection['name']}... waiting for login...",
                            hpe.CYAN,
                            "info",
                        )
                        self._page.update()
                except Exception as ex:
                    logger.exception("Failed to fill SAP login fields")
                    self._set_local_status(f"SAP login failed: {str(ex)[:120]}", hpe.ERROR, "error")
                    self._clear_connection_state()
                    self._update_indicator(False)
                    audit_event(
                        "sap_connect_end",
                        "failure",
                        **build_audit_context(
                            connection=selected_connection,
                            sap_user=username,
                            audit_session_id=connect_audit_session_id,
                            trigger_mode="manual",
                        ).to_payload(),
                        details={"error": str(ex)[:240]},
                    )
                    return

            start_time = time.time()
            while time.time() - start_time < SAP_CONNECT_TIMEOUT:
                time.sleep(2)
                try:
                    session, user = self._find_session_in_connection(
                        matching_connection, require_user=True
                    )
                    if session:
                        self._attach_session(
                            session, user, selected_connection, connect_audit_session_id
                        )
                        return
                except Exception:
                    logger.debug("Waiting for direct SAP connection session", exc_info=True)

                try:
                    app = get_running_application(win32com.client) or app
                    session, user = self._find_matching_session(
                        app, selected_connection, require_user=True
                    )
                    if session:
                        self._attach_session(
                            session, user, selected_connection, connect_audit_session_id
                        )
                        return
                except Exception:
                    logger.debug("Waiting for SAP login", exc_info=True)

                elapsed = int(time.time() - start_time)
                self._set_local_status(f"Waiting for SAP login... ({elapsed}s)", hpe.CYAN, "info")
                self._page.update()

            app = get_running_application(win32com.client) or app
            self._log_sap_diagnostics(app, selected_connection, "connect-timeout")

            timeout_message = "SAP opened, but login is not complete yet. Finish login in SAP and click Connect again."
            if matching_connection and connection_is_disabled_by_server(matching_connection):
                timeout_message = (
                    "SAP opened, but SAP GUI scripting is disabled for this connection. "
                    "Enable scripting in SAP/client settings or use a scriptable session."
                )

            self._set_local_status(timeout_message, hpe.WARNING, "warning")
            self._clear_connection_state()
            self._update_indicator(False)
            audit_event(
                "sap_connect_end",
                "partial",
                **build_audit_context(
                    connection=selected_connection,
                    sap_user=username,
                    audit_session_id=connect_audit_session_id,
                    trigger_mode="manual",
                ).to_payload(),
                details={"reason": timeout_message},
            )

        except Exception as ex:
            logger.exception("SAP connect flow failed")
            self._set_local_status(f"Error: {str(ex)[:80]}", hpe.ERROR, "error")
            self._clear_connection_state()
            self._update_indicator(False)
            fallback_user = self.state.current_user or (username if "username" in locals() else "")
            fallback_session_id = (
                connect_audit_session_id if "connect_audit_session_id" in locals() else ""
            )
            audit_event(
                "sap_connect_end",
                "failure",
                **build_audit_context(
                    connection=selected_connection,
                    sap_user=fallback_user,
                    audit_session_id=fallback_session_id,
                    trigger_mode="manual",
                ).to_payload(),
                details={"error": str(ex)[:240]},
            )
        finally:
            self._set_connect_button_busy(False)
            self.state.show_progress(False)
            self._page.update()
            pythoncom.CoUninitialize()

    def _on_profile_select(self, e):
        """Handle profile selection."""
        if not self.profile_dropdown.value:
            return

        profile = self._profile_by_name(self.profile_dropdown.value)
        if profile:
            self._load_profile_data(profile)
            self._page.update()

    def _load_profile_data(self, profile: dict):
        """Load profile data into fields."""
        self._loaded_profile = profile
        connection = self._get_connection_by_value(profile.get("system", ""))
        if connection:
            self.system_dropdown.value = connection["id"]

        self.client_field.value = profile.get("client", "100")
        self.user_field.value = profile.get("user", "")
        self.language_field.value = profile.get("language", "EN")
        auth_mode = profile.get("auth_mode", AUTH_MODE_MANUAL)
        if auth_mode == AUTH_MODE_STORED and not self.state.keyring_status.get("available"):
            auth_mode = AUTH_MODE_MANUAL
        self.auth_mode_dropdown.value = auth_mode
        self.password_field.value = ""
        self.delete_profile_btn.visible = True
        self._apply_auth_mode_ui()
        self._refresh_selected_system_summary()
        if auth_mode == AUTH_MODE_STORED:
            if self._stored_credential_exists(profile):
                self._set_local_status(
                    f"Loaded profile: {profile['name']}. Stored credential ready.",
                    hpe.HPE_GREEN,
                    "success",
                )
            else:
                self._set_local_status(
                    f"Loaded profile: {profile['name']}. Stored credential not found; save a new password.",
                    hpe.WARNING,
                    "warning",
                )
        else:
            self._set_local_status(f"Loaded profile: {profile['name']}", hpe.CYAN, "info")

    def _on_system_select(self, e):
        """Handle system selection."""
        connection = self._get_selected_connection()
        self._refresh_selected_system_summary()
        if connection:
            self._set_local_status(
                f"Selected: {connection['name']} - {connection['server']}",
                hpe.CYAN,
                "info",
            )
            self._page.update()

    def _on_auth_mode_change(self, e):
        """React to auth-mode changes."""
        if self.auth_mode_dropdown.value == AUTH_MODE_STORED and not self.state.keyring_status.get(
            "available"
        ):
            self.auth_mode_dropdown.value = AUTH_MODE_MANUAL
            self._set_local_status(
                f"Stored credentials unavailable: {self.state.keyring_status.get('reason', 'Keyring unavailable')}",
                hpe.WARNING,
                "warning",
            )
        self._apply_auth_mode_ui()
        self._page.update()

    def _on_save_profile(self, e):
        """Save current inputs as profile metadata and optional keyring secret."""
        selected_connection = self._get_selected_connection()
        if not selected_connection:
            self._set_local_status("Select an SAP system first", hpe.ERROR, "error")
            return

        auth_mode = self._selected_auth_mode()
        username = (self.user_field.value or "").strip()
        password = self.password_field.value or ""
        language = (self.language_field.value or "EN").strip() or "EN"
        client = (self.client_field.value or "100").strip() or "100"

        if auth_mode == AUTH_MODE_STORED and not self.state.keyring_status.get("available"):
            reason = self.state.keyring_status.get("reason", "Keyring unavailable")
            self._set_local_status(f"Stored credentials unavailable: {reason}", hpe.ERROR, "error")
            return

        if auth_mode == AUTH_MODE_STORED and not username:
            self._set_local_status(
                "Username is required for stored credentials", hpe.ERROR, "error"
            )
            return

        connection_label = selected_connection.get("name") or selected_connection.get("sid")
        default_name = f"{connection_label}_{username}" if username else connection_label
        name = (
            self._loaded_profile.get("name", default_name) if self._loaded_profile else default_name
        )
        credential_ref = build_credential_ref(name)
        previous_profile = self._loaded_profile or {}

        if auth_mode == AUTH_MODE_STORED:
            existing_password = get_password(credential_ref)
            if password:
                store_password(credential_ref, password)
                audit_event("credential_store", "success", sap_user=username)
            elif not existing_password:
                self._set_local_status("Enter a password to store securely", hpe.ERROR, "error")
                return
        elif previous_profile.get("auth_mode") == AUTH_MODE_STORED and previous_profile.get(
            "credential_ref"
        ):
            deleted = delete_password(previous_profile["credential_ref"])
            audit_event(
                "credential_delete",
                "success" if deleted else "warning",
                sap_user=previous_profile.get("user", ""),
            )

        profile = Profile(
            name=name,
            system=selected_connection["name"],
            sid=selected_connection.get("sid", ""),
            client=client,
            user=username,
            language=language,
            auth_mode=auth_mode,
            credential_ref=credential_ref if auth_mode == AUTH_MODE_STORED else "",
        )

        if not add_or_update_profile(profile):
            self._set_local_status("Failed to save profile", hpe.ERROR, "error")
            return

        self.password_field.value = ""
        self._update_profiles_state()
        self.profile_dropdown.value = name
        self._loaded_profile = profile.to_dict()
        self.delete_profile_btn.visible = True
        self._apply_auth_mode_ui()
        self._refresh_selected_system_summary()
        if auth_mode == AUTH_MODE_STORED:
            status_message = (
                f"Profile '{name}' saved. Stored password updated."
                if password
                else f"Profile '{name}' saved. Existing stored password retained."
            )
        else:
            status_message = f"Profile '{name}' saved"
        self._set_local_status(status_message, hpe.HPE_GREEN, "success")
        audit_event("profile_save", "success", sap_user=username)
        self._page.update()

    def _on_delete_profile(self, e):
        """Delete the currently selected profile."""
        if not self._loaded_profile:
            return

        profile = self._loaded_profile
        credential_checkbox = ft.Checkbox(
            label="Delete stored credential too",
            value=bool(profile.get("credential_ref")),
            visible=bool(profile.get("credential_ref")),
        )

        def handle_delete():
            deleted_credential = False
            if credential_checkbox.visible and credential_checkbox.value:
                deleted_credential = delete_password(profile.get("credential_ref", ""))
                audit_event(
                    "credential_delete",
                    "success" if deleted_credential else "warning",
                    sap_user=profile.get("user", ""),
                )

            delete_profile(profile["name"])
            audit_event("profile_delete", "success", sap_user=profile.get("user", ""))
            self._loaded_profile = None
            self._update_profiles_state()
            self.profile_dropdown.value = None
            self.password_field.value = ""
            self.delete_profile_btn.visible = False
            if self.state.profiles:
                self.profile_dropdown.value = self.state.profiles[0]["name"]
                self._load_profile_data(self.state.profiles[0])
            else:
                self.auth_mode_dropdown.value = AUTH_MODE_MANUAL
                self._apply_auth_mode_ui()
                self._refresh_selected_system_summary()
            self._set_local_status(f"Profile '{profile['name']}' deleted", hpe.HPE_GREEN, "success")
            self._page.update()

        show_confirm_dialog(
            self._page,
            "Delete Profile",
            f"Delete profile '{profile['name']}'?",
            handle_delete,
            confirm_text="Delete profile",
            extra_content=credential_checkbox,
        )

    def _on_connect_click(self, e):
        """Handle connect button click."""
        selected_connection = self._get_selected_connection()
        if not selected_connection:
            self._set_local_status("Select SAP system", hpe.ERROR, "error")
            return

        if not selected_connection.get("name"):
            self._set_local_status(
                "Selected SAP system is missing a SAP Logon entry name", hpe.ERROR, "error"
            )
            return

        self._set_local_status("Opening SAP connection...", hpe.CYAN, "info")
        self.state.show_progress(True)
        self._set_connect_button_busy(True)
        self._page.update()

        thread = threading.Thread(
            target=self._connect_worker, args=(selected_connection,), daemon=True
        )
        thread.start()

    def _update_indicator(self, connected: bool, user: str = ""):
        """Update connection indicator."""
        if connected:
            color = hpe.HPE_GREEN
            message = f"Connected: {user}"
        else:
            color = hpe.ERROR
            message = "Disconnected"

        self.indicator_icon.color = color
        self.indicator_text.value = message
        self.indicator_text.color = color
        self.connection_indicator.bgcolor = ft.Colors.with_opacity(0.12, color)
        self.connection_indicator.border = ft.border.all(1, ft.Colors.with_opacity(0.18, color))
