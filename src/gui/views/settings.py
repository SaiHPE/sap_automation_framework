"""
Settings view for retention and audit configuration.
"""

import flet as ft

from src.config.settings import Settings, save_settings
from src.gui import hpe_colors as hpe
from src.gui.components.common import InlineStatus, apply_panel_style, build_section_header
from src.gui.layout import DESKTOP_BREAKPOINTS
from src.services.retention import run_retention_cleanup
from src.utils.audit import audit_event, initialize_audit
from src.utils.constants import APP_DATA_ROOT


class SettingsView(ft.Container):
    """Application settings and operational health view."""

    def __init__(self, app_page: ft.Page, state):
        super().__init__()
        self._page = app_page
        self.state = state
        self._build()

    def _build(self):
        """Build the settings UI."""
        current = Settings.from_dict(self.state.settings)

        self.storage_root_text = ft.Text(
            str(APP_DATA_ROOT),
            selectable=True,
            size=12,
            color=hpe.TEXT_SECONDARY,
            max_lines=2,
            overflow=ft.TextOverflow.ELLIPSIS,
        )
        self.keyring_status_card = self._build_health_card(
            "Credential Storage", self._keyring_status_text(), "keyring"
        )
        self.audit_status_card = self._build_health_card(
            "Audit Logging", self._audit_status_text(), "audit"
        )

        self.export_retention = ft.TextField(
            label="Export Retention (days)",
            value=str(current.export_retention_days),
            expand=True,
        )
        self.history_retention = ft.TextField(
            label="History Retention (days)",
            value=str(current.history_retention_days),
            expand=True,
        )
        self.debug_log_retention = ft.TextField(
            label="Debug Log Retention (days)",
            value=str(current.debug_log_retention_days),
            expand=True,
        )
        self.windows_event_logging = ft.Switch(
            label="Enable Windows Event Log audit",
            value=current.windows_event_logging_enabled,
        )

        self.save_btn = ft.ElevatedButton(
            "Save Settings",
            icon=ft.Icons.SAVE_OUTLINED,
            on_click=self._on_save,
            style=ft.ButtonStyle(
                bgcolor=hpe.HPE_GREEN,
                color=hpe.WHITE,
                shape=ft.RoundedRectangleBorder(radius=12),
            ),
        )
        self.cleanup_btn = ft.OutlinedButton(
            "Run Cleanup Now",
            icon=ft.Icons.CLEANING_SERVICES_OUTLINED,
            on_click=self._on_cleanup,
        )
        self.status_surface = InlineStatus("", "neutral")

        storage_card = ft.Container(
            content=ft.Column(
                [
                    build_section_header(
                        "Managed Storage",
                        "Application-owned data is stored locally under Local AppData.",
                    ),
                    ft.Text("Storage Root", size=13, weight=ft.FontWeight.W_600),
                    self.storage_root_text,
                ],
                spacing=12,
                tight=True,
            ),
            col={"sm": 12, "md": 12, "lg": 12},
        )
        apply_panel_style(storage_card, padding=18)

        health_card = ft.Container(
            content=ft.Column(
                [
                    build_section_header(
                        "Operational Health", "Review local credential and audit readiness."
                    ),
                    self.keyring_status_card,
                    self.audit_status_card,
                ],
                spacing=12,
                tight=True,
            ),
            col={"sm": 12, "md": 5, "lg": 5},
        )
        apply_panel_style(health_card, padding=18)

        retention_card = ft.Container(
            content=ft.Column(
                [
                    build_section_header(
                        "Retention Controls",
                        "Adjust managed export, history, and debug log retention.",
                    ),
                    ft.ResponsiveRow(
                        controls=[
                            ft.Container(
                                content=self.export_retention, col={"sm": 12, "md": 12, "lg": 12}
                            ),
                            ft.Container(
                                content=self.history_retention, col={"sm": 12, "md": 12, "lg": 12}
                            ),
                            ft.Container(
                                content=self.debug_log_retention, col={"sm": 12, "md": 12, "lg": 12}
                            ),
                        ],
                        columns=12,
                        breakpoints=DESKTOP_BREAKPOINTS,
                        spacing=10,
                        run_spacing=10,
                    ),
                    self.windows_event_logging,
                    ft.Row([self.save_btn, self.cleanup_btn], spacing=10, wrap=True),
                    self.status_surface,
                ],
                spacing=14,
                tight=True,
            ),
            col={"sm": 12, "md": 7, "lg": 7},
        )
        apply_panel_style(retention_card, padding=18)

        self.content = ft.ResponsiveRow(
            controls=[storage_card, health_card, retention_card],
            columns=12,
            breakpoints=DESKTOP_BREAKPOINTS,
            spacing=18,
            run_spacing=18,
        )

        self.padding = 0
        self.expand = False

    def _set_local_status(self, message: str, tone: str):
        """Update the local status surface and footer status."""
        palette = {
            "neutral": hpe.TEXT_SECONDARY,
            "info": hpe.CYAN,
            "success": hpe.HPE_GREEN,
            "warning": hpe.WARNING,
            "error": hpe.ERROR,
        }
        self.status_surface.set_state(message, tone)
        self.state.set_status(message, palette.get(tone, hpe.TEXT_SECONDARY))

    def _build_health_card(self, title: str, message: str, health_type: str) -> ft.Control:
        """Create a compact health summary card."""
        if health_type == "keyring":
            available = bool((self.state.keyring_status or {}).get("available"))
        else:
            available = bool((self.state.audit_status or {}).get("available"))

        color = hpe.HPE_GREEN if available else hpe.WARNING
        icon = ft.Icons.CHECK_CIRCLE if available else ft.Icons.WARNING_AMBER_ROUNDED

        return ft.Container(
            content=ft.Row(
                [
                    ft.Container(
                        content=ft.Icon(icon, color=color, size=18),
                        padding=ft.Padding.all(10),
                        border_radius=12,
                        bgcolor=ft.Colors.with_opacity(0.10, color),
                    ),
                    ft.Column(
                        [
                            ft.Text(title, size=13, weight=ft.FontWeight.W_600),
                            ft.Text(message, size=11, color=hpe.TEXT_SECONDARY),
                        ],
                        spacing=4,
                        expand=True,
                    ),
                ],
                spacing=12,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
            ),
            padding=ft.Padding.symmetric(horizontal=14, vertical=12),
            border_radius=16,
            bgcolor=ft.Colors.with_opacity(0.05, hpe.WHITE),
            border=ft.border.all(1, ft.Colors.with_opacity(0.10, hpe.WHITE)),
        )

    def _keyring_status_text(self) -> str:
        """Render keyring backend health."""
        status = self.state.keyring_status or {}
        if status.get("available"):
            return f"Windows credential backend ready: {status.get('backend_name', 'Available')}"
        reason = status.get("reason") or "Unavailable"
        return f"Credential backend unavailable: {reason}"

    def _audit_status_text(self) -> str:
        """Render Windows Event Log audit health."""
        status = self.state.audit_status or {}
        if status.get("available"):
            return f"Windows Event Log source active: {status.get('source', 'SAP Automation')}"
        reason = status.get("reason") or "Unavailable"
        return f"Windows Event Log unavailable: {reason}"

    def _refresh_health_cards(self):
        """Refresh the rendered health cards after a settings save."""
        self.keyring_status_card = self._build_health_card(
            "Credential Storage", self._keyring_status_text(), "keyring"
        )
        self.audit_status_card = self._build_health_card(
            "Audit Logging", self._audit_status_text(), "audit"
        )

    def _on_save(self, e):
        """Persist settings and refresh audit health."""
        try:
            settings = Settings(
                storage_root=str(APP_DATA_ROOT),
                export_retention_days=int(self.export_retention.value or "30"),
                history_retention_days=int(self.history_retention.value or "90"),
                debug_log_retention_days=int(self.debug_log_retention.value or "30"),
                windows_event_logging_enabled=bool(self.windows_event_logging.value),
            )
        except ValueError:
            self._set_local_status("Retention values must be whole numbers", "error")
            self._page.update()
            return

        if not save_settings(settings):
            self._set_local_status("Failed to save settings", "error")
            self._page.update()
            return

        self.state.settings = settings.to_dict()
        audit_status = initialize_audit(settings)
        self.state.audit_status = {
            "available": audit_status.available,
            "source": audit_status.source,
            "reason": audit_status.reason,
        }

        # Rebuild the full view so the health cards stay accurate without changing state interfaces.
        self._build()
        audit_event("settings_change", "success")
        self._set_local_status("Settings saved", "success")
        self._page.update()

    def _on_cleanup(self, e):
        """Run a local retention cleanup immediately."""
        summary = run_retention_cleanup(
            Settings.from_dict(self.state.settings), trigger_mode="manual"
        )
        self._set_local_status(
            f"Cleanup complete: exports={summary['exports_removed']}, history={summary['history_removed']}, logs={summary['logs_removed']}",
            "success",
        )
        self._page.update()
