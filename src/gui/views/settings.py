"""
Settings view for retention and audit configuration.
"""
import flet as ft

from src.config.settings import Settings, save_settings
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

        self.storage_root_text = ft.Text(str(APP_DATA_ROOT), selectable=True, size=12)
        self.keyring_text = ft.Text(self._keyring_status_text(), size=12)
        self.audit_text = ft.Text(self._audit_status_text(), size=12)

        self.export_retention = ft.TextField(
            label="Export Retention (days)",
            width=220,
            value=str(current.export_retention_days),
        )
        self.history_retention = ft.TextField(
            label="History Retention (days)",
            width=220,
            value=str(current.history_retention_days),
        )
        self.debug_log_retention = ft.TextField(
            label="Debug Log Retention (days)",
            width=220,
            value=str(current.debug_log_retention_days),
        )
        self.windows_event_logging = ft.Switch(
            label="Enable Windows Event Log audit",
            value=current.windows_event_logging_enabled,
        )

        self.save_btn = ft.ElevatedButton("Save Settings", on_click=self._on_save)
        self.cleanup_btn = ft.OutlinedButton("Run Cleanup Now", on_click=self._on_cleanup)
        self.status_text = ft.Text("", size=12, color=ft.Colors.GREY_400)

        self.content = ft.Column(
            [
                ft.Text("Settings", size=16, weight=ft.FontWeight.W_500),
                ft.Text("Managed Storage Root", size=13, weight=ft.FontWeight.W_500),
                self.storage_root_text,
                ft.Divider(height=10),
                ft.Text("Credential and Audit Health", size=13, weight=ft.FontWeight.W_500),
                self.keyring_text,
                self.audit_text,
                ft.Divider(height=10),
                ft.Text("Retention", size=13, weight=ft.FontWeight.W_500),
                ft.Row(
                    [
                        self.export_retention,
                        self.history_retention,
                        self.debug_log_retention,
                    ],
                    spacing=12,
                    wrap=True,
                ),
                self.windows_event_logging,
                ft.Row([self.save_btn, self.cleanup_btn], spacing=12),
                self.status_text,
            ],
            spacing=12,
            scroll=ft.ScrollMode.AUTO,
        )

        self.padding = 20
        self.bgcolor = ft.Colors.with_opacity(0.05, ft.Colors.WHITE)
        self.border_radius = 10
        self.expand = True

    def _keyring_status_text(self) -> str:
        """Render keyring backend health."""
        status = self.state.keyring_status or {}
        if status.get("available"):
            return f"Keyring backend: {status.get('backend_name', 'Available')}"
        reason = status.get("reason") or "Unavailable"
        return f"Keyring backend unavailable: {reason}"

    def _audit_status_text(self) -> str:
        """Render Windows Event Log audit health."""
        status = self.state.audit_status or {}
        if status.get("available"):
            return f"Windows Event Log source active: {status.get('source', 'SAP Automation')}"
        reason = status.get("reason") or "Unavailable"
        return f"Windows Event Log unavailable: {reason}"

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
            self.status_text.value = "Retention values must be whole numbers"
            self.status_text.color = ft.Colors.RED_400
            self._page.update()
            return

        if not save_settings(settings):
            self.status_text.value = "Failed to save settings"
            self.status_text.color = ft.Colors.RED_400
            self._page.update()
            return

        self.state.settings = settings.to_dict()
        audit_status = initialize_audit(settings)
        self.state.audit_status = {
            "available": audit_status.available,
            "source": audit_status.source,
            "reason": audit_status.reason,
        }
        self.audit_text.value = self._audit_status_text()
        self.status_text.value = "Settings saved"
        self.status_text.color = ft.Colors.GREEN_400
        audit_event("settings_change", "application_settings", "success")
        self._page.update()

    def _on_cleanup(self, e):
        """Run a local retention cleanup immediately."""
        summary = run_retention_cleanup(Settings.from_dict(self.state.settings))
        self.status_text.value = (
            f"Cleanup complete: exports={summary['exports_removed']}, "
            f"history={summary['history_removed']}, logs={summary['logs_removed']}"
        )
        self.status_text.color = ft.Colors.GREEN_400
        self._page.update()
