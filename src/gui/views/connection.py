"""
Connection view - SAP connection management section.
"""
import logging
import time
from typing import Dict, Optional

import flet as ft

from src.gui import hpe_colors as hpe

logger = logging.getLogger(__name__)


class ConnectionView(ft.Container):
    """SAP Connection section with profile management."""

    def __init__(self, app_page: ft.Page, state):
        super().__init__()
        self._page = app_page
        self.state = state
        self._build()

    def _build(self):
        """Build the connection view UI."""
        self.profile_dropdown = ft.Dropdown(
            label="Profile",
            options=[
                ft.dropdown.Option(key=p["name"], text=p["name"])
                for p in self.state.profiles
            ],
            width=180,
            on_select=self._on_profile_select,
        )

        self.system_dropdown = ft.Dropdown(
            label="SAP System",
            options=[
                ft.dropdown.Option(
                    key=c["id"],
                    text=f"{c['name']} ({c['sid']})",
                )
                for c in self.state.sap_connections
            ],
            width=220,
            on_select=self._on_system_select,
        )

        if self.state.sap_connections:
            self.system_dropdown.value = self.state.sap_connections[0]["id"]

        self.client_field = ft.TextField(label="Client (optional)", width=120, value="100")
        self.user_field = ft.TextField(label="Username (optional)", width=170, value="")
        self.password_field = ft.TextField(
            label="Password (optional)",
            password=True,
            can_reveal_password=True,
            width=170,
        )

        self.connect_btn = ft.ElevatedButton(
            content=ft.Row(
                [
                    ft.Icon(ft.Icons.LINK, size=18),
                    ft.Text("Connect"),
                ],
                spacing=5,
                tight=True,
            ),
            on_click=self._on_connect_click,
            style=ft.ButtonStyle(
                bgcolor=hpe.HPE_GREEN,
                color=hpe.WHITE,
            ),
        )

        self.save_profile_btn = ft.IconButton(
            icon=ft.Icons.SAVE,
            tooltip="Save Profile",
            on_click=self._on_save_profile,
        )

        self.indicator_icon = ft.Icon(ft.Icons.CIRCLE, color=ft.Colors.RED_400, size=12)
        self.indicator_text = ft.Text("Disconnected", size=12)
        self.connection_indicator = ft.Container(
            content=ft.Row(
                [
                    self.indicator_icon,
                    self.indicator_text,
                ],
                spacing=5,
            ),
            padding=ft.Padding(10, 5, 10, 5),
            border_radius=20,
            bgcolor=ft.Colors.with_opacity(0.1, ft.Colors.WHITE),
        )

        if self.state.profiles:
            self.profile_dropdown.value = self.state.profiles[0]["name"]
            self._load_profile_data(self.state.profiles[0])

        self.content = ft.Column(
            [
                ft.Row(
                    [
                        ft.Text("SAP Connection", size=16, weight=ft.FontWeight.W_500),
                        self.connection_indicator,
                    ],
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                ),
                ft.Row(
                    [
                        self.profile_dropdown,
                        self.system_dropdown,
                        self.client_field,
                    ],
                    spacing=10,
                    wrap=True,
                ),
                ft.Row(
                    [
                        self.user_field,
                        self.password_field,
                        self.save_profile_btn,
                        self.connect_btn,
                    ],
                    spacing=10,
                    wrap=True,
                ),
            ],
            spacing=12,
        )

        self.padding = 20
        self.bgcolor = ft.Colors.with_opacity(0.05, ft.Colors.WHITE)
        self.border_radius = 10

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

    def _get_running_application(self, win32com_client):
        """Return the active SAP GUI scripting engine if SAP is already running."""
        try:
            sap_gui = win32com_client.GetObject("SAPGUI")
            return sap_gui.GetScriptingEngine
        except Exception:
            return None

    def _connection_matches(self, connection, selected: Dict) -> bool:
        """Match a live SAP GUI connection to the selected SAP Logon entry."""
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

    def _find_matching_session(self, app, selected: Dict, require_user: bool = True):
        """Find a SAP session for the selected SAP Logon entry."""
        for conn_idx in range(app.Children.Count):
            connection = app.Children(conn_idx)
            if selected and not self._connection_matches(connection, selected):
                continue

            for session_idx in range(connection.Children.Count):
                session = connection.Children(session_idx)
                user = (session.Info.User or "").strip()
                if user or not require_user:
                    return session, user

        return None, ""

    def _attach_session(self, session, user: str, selected_connection: Dict):
        """Store the SAP session in shared state and update UI."""
        self.state.session = session
        self.state.sap_connected = True
        self.state.current_user = user
        self._update_indicator(True, user)
        self.state.set_status(
            f"Connected to {selected_connection['name']} as {user}",
            ft.Colors.GREEN_400,
        )
        self.state.show_progress(False)
        self.state.notify_connect()
        self._page.update()

    def _prefill_login_screen(self, session):
        """Populate the SAP login screen if optional credentials were provided."""
        if not session:
            return

        client = (self.client_field.value or "").strip()
        user = (self.user_field.value or "").strip()
        password = self.password_field.value or ""
        language = ""

        if not any([client, user, password, language]):
            return

        try:
            client_field = session.FindById("wnd[0]/usr/txtRSYST-MANDT", False)
            user_field = session.FindById("wnd[0]/usr/txtRSYST-BNAME", False)
            password_field = session.FindById("wnd[0]/usr/pwdRSYST-BCODE", False)
            language_field = session.FindById("wnd[0]/usr/txtRSYST-LANGU", False)

            if client_field and client:
                client_field.Text = client
            if user_field and user:
                user_field.Text = user
            if password_field and password:
                password_field.Text = password
            if language_field and language:
                language_field.Text = language

            if user or password or client:
                session.FindById("wnd[0]", False).sendVKey(0)
        except Exception:
            logger.debug("Login screen prefill skipped", exc_info=True)

    def _on_profile_select(self, e):
        """Handle profile selection."""
        if not self.profile_dropdown.value:
            return

        for profile in self.state.profiles:
            if profile["name"] == self.profile_dropdown.value:
                self._load_profile_data(profile)
                self._page.update()
                break

    def _load_profile_data(self, profile: dict):
        """Load profile data into fields."""
        connection = self._get_connection_by_value(profile.get("system", ""))
        if connection:
            self.system_dropdown.value = connection["id"]

        self.client_field.value = profile.get("client", "100")
        self.user_field.value = profile.get("user", "")
        self.password_field.value = profile.get("password", "")

        self.state.set_status(f"Loaded profile: {profile['name']}", ft.Colors.BLUE_400)

    def _on_system_select(self, e):
        """Handle system selection."""
        connection = self._get_selected_connection()
        if connection:
            self.state.set_status(
                f"Selected: {connection['name']} - {connection['server']}",
                ft.Colors.BLUE_400,
            )
            self._page.update()

    def _on_save_profile(self, e):
        """Save current inputs as profile."""
        selected_connection = self._get_selected_connection()
        if not selected_connection:
            self.state.set_status("Select system", ft.Colors.RED_400)
            return

        from src.config.profiles import Profile, add_or_update_profile, load_profiles

        connection_label = selected_connection.get("name") or selected_connection.get("sid")
        profile_suffix = (self.user_field.value or "").strip()
        name = f"{connection_label}_{profile_suffix}" if profile_suffix else connection_label
        profile = Profile(
            name=name,
            system=selected_connection["id"],
            client=self.client_field.value,
            user=self.user_field.value,
            password=self.password_field.value,
        )

        add_or_update_profile(profile)

        profiles = load_profiles()
        self.state.profiles = [profile.to_dict() for profile in profiles]
        self.profile_dropdown.options = [
            ft.dropdown.Option(key=profile["name"], text=profile["name"])
            for profile in self.state.profiles
        ]
        self.profile_dropdown.value = name

        self.state.set_status(f"Profile '{name}' saved", ft.Colors.GREEN_400)
        self._page.update()

    def _on_connect_click(self, e):
        """Handle connect button click."""
        selected_connection = self._get_selected_connection()
        if not selected_connection:
            self.state.set_status("Select SAP system", ft.Colors.RED_400)
            return

        connection_name = selected_connection.get("name")
        if not connection_name:
            self.state.set_status(
                "Selected SAP system is missing a SAP Logon entry name",
                ft.Colors.RED_400,
            )
            return

        self.state.set_status("Opening SAP connection...", ft.Colors.BLUE_400)
        self.state.show_progress(True)
        self._page.update()

        try:
            import win32com.client
            app = self._get_running_application(win32com.client)

            if app:
                session, user = self._find_matching_session(app, selected_connection, require_user=True)
                if session and user:
                    self._attach_session(session, user, selected_connection)
                    return

                login_session, _ = self._find_matching_session(app, selected_connection, require_user=False)
            else:
                login_session = None

            if not login_session:
                app = win32com.client.Dispatch("Sapgui.ScriptingCtrl.1")
                try:
                    connection = app.OpenConnection(connection_name, True)
                except Exception as ex:
                    error_text = ""
                    try:
                        error_text = (app.ConnectionErrorText or "").strip()
                    except Exception:
                        pass
                    message = error_text or str(ex)
                    self.state.set_status(f"SAP connection failed: {message[:120]}", ft.Colors.RED_400)
                    self.state.sap_connected = False
                    self._update_indicator(False)
                    self.state.show_progress(False)
                    self._page.update()
                    return

                self.state.set_status(
                    f"SAP opened for {selected_connection['name']}... waiting for login...",
                    ft.Colors.BLUE_400,
                )
                self._page.update()
                try:
                    if connection and connection.Children.Count > 0:
                        login_session = connection.Children(0)
                except Exception:
                    login_session = None

            self._prefill_login_screen(login_session)

            max_wait = 30
            start_time = time.time()

            while time.time() - start_time < max_wait:
                time.sleep(2)
                try:
                    app = self._get_running_application(win32com.client) or app
                    if app and app.Children.Count > 0:
                        session, user = self._find_matching_session(app, selected_connection, require_user=True)
                        if session and user:
                            self._attach_session(session, user, selected_connection)
                            return
                except Exception:
                    pass

                elapsed = int(time.time() - start_time)
                self.state.set_status(
                    f"Waiting for SAP login... ({elapsed}s)",
                    ft.Colors.BLUE_400,
                )
                self._page.update()

            self.state.set_status(
                "SAP opened, but login is not complete yet. Finish login in SAP and click Connect again.",
                ft.Colors.AMBER_400,
            )
            self.state.sap_connected = False

        except Exception as ex:
            self.state.set_status(f"Error: {str(ex)[:50]}", ft.Colors.RED_400)
            self.state.sap_connected = False
            self._update_indicator(False)

        self.state.show_progress(False)
        self._page.update()

    def _update_indicator(self, connected: bool, user: str = ""):
        """Update connection indicator."""
        if connected:
            self.indicator_icon.color = ft.Colors.GREEN_400
            self.indicator_text.value = f"Connected: {user}"
        else:
            self.indicator_icon.color = ft.Colors.RED_400
            self.indicator_text.value = "Disconnected"
