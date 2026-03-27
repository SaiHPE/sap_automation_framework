"""
History view - Execution history section.
"""

from datetime import datetime
import logging

import flet as ft

from src.gui import hpe_colors as hpe
from src.gui.components.common import (
    InlineStatus,
    apply_panel_style,
    build_empty_state,
    build_meta_chip,
    build_section_header,
    show_confirm_dialog,
)
from src.gui.layout import DASHBOARD_BREAKPOINTS
from src.services.history_service import delete_history_entry, load_history
from src.utils.audit import audit_event

logger = logging.getLogger(__name__)


class HistoryView(ft.Container):
    """Execution history section."""

    def __init__(self, app_page: ft.Page, state):
        super().__init__()
        self._page = app_page
        self.state = state
        self._build()

        self.state.on_history_update(self.refresh)

    def _build(self):
        """Build the history view UI."""
        self.refresh_btn = ft.IconButton(
            icon=ft.Icons.REFRESH,
            icon_size=20,
            tooltip="Refresh history",
            on_click=lambda e: self.state.notify_history_update(),
        )

        self.history_summary = ft.Text(
            "",
            size=11,
            color=hpe.TEXT_MUTED,
        )
        self.inline_status = InlineStatus("", "neutral")
        self.history_list = ft.ListView(expand=True, spacing=8, padding=0)

        self.content = ft.Column(
            [
                build_section_header(
                    "Execution History",
                    "Recent transaction runs and their generated outputs.",
                    actions=[self.refresh_btn],
                ),
                self.history_summary,
                self.inline_status,
                self.history_list,
            ],
            spacing=12,
            expand=True,
            tight=True,
        )

        apply_panel_style(self, padding=18)
        self.refresh()

    def _set_local_status(self, message: str, tone: str):
        """Update the local status surface and footer."""
        palette = {
            "neutral": hpe.TEXT_SECONDARY,
            "info": hpe.CYAN,
            "success": hpe.HPE_GREEN,
            "warning": hpe.WARNING,
            "error": hpe.ERROR,
        }
        self.inline_status.set_state(message, tone)
        self.state.set_status(message, palette.get(tone, hpe.TEXT_SECONDARY))

    def refresh(self):
        """Refresh history list."""
        history = load_history()
        self.state.history = history
        if history:
            latest = history[0]
            latest_tcode = latest.get("transaction", "Run")
            latest_status = latest.get("status", "Unknown")
            self.history_summary.value = (
                f"{len(history)} recorded runs. Latest: {latest_tcode} ({latest_status})."
            )
        else:
            self.history_summary.value = "No local execution history recorded yet."

        self.history_list.controls.clear()

        if not history:
            self.history_list.controls.append(
                build_empty_state(
                    ft.Icons.HISTORY_OUTLINED,
                    "No history yet",
                    "Completed transaction runs will appear here with status and output details.",
                )
            )
        else:
            for entry in history[:20]:
                self.history_list.controls.append(self._create_history_row(entry))

        self._page.update()

    def _create_history_row(self, entry: dict) -> ft.Control:
        """Create a history entry row."""
        try:
            ts = datetime.fromisoformat(entry.get("timestamp", ""))
            time_str = ts.strftime("%Y-%m-%d %H:%M")
        except Exception:
            time_str = "Unknown time"

        status = entry.get("status", "Unknown")
        if status == "Success":
            color = hpe.HPE_GREEN
            icon = ft.Icons.CHECK_CIRCLE
        elif status == "Error":
            color = hpe.ERROR
            icon = ft.Icons.ERROR_OUTLINE
        else:
            color = hpe.TEXT_SECONDARY
            icon = ft.Icons.INFO_OUTLINE

        tcode = entry.get("transaction", "?")
        outputs = []
        if entry.get("excel"):
            outputs.append(build_meta_chip("Excel", color=hpe.HPE_GREEN, icon=ft.Icons.TABLE_CHART))
        if entry.get("screenshot"):
            outputs.append(
                build_meta_chip("Screenshot", color=hpe.CYAN, icon=ft.Icons.PHOTO_LIBRARY_OUTLINED)
            )
        if entry.get("pdf"):
            outputs.append(build_meta_chip("PDF", color=hpe.ERROR, icon=ft.Icons.PICTURE_AS_PDF))

        details = (
            entry.get("error")
            if status == "Error"
            else "Managed outputs available"
            if outputs
            else "No managed outputs"
        )

        actions = ft.Row(
            [
                ft.TextButton(
                    "Delete",
                    icon=ft.Icons.DELETE_OUTLINE,
                    on_click=lambda e, entry_id=entry.get("id", ""): self._confirm_delete_entry(
                        entry_id
                    ),
                )
            ],
            spacing=4,
            wrap=True,
        )

        return ft.Container(
            content=ft.ResponsiveRow(
                [
                    ft.Container(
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
                                        ft.Row(
                                            [
                                                ft.Text(tcode, size=12, weight=ft.FontWeight.W_700),
                                                ft.Container(
                                                    content=ft.Text(status, size=10, color=color),
                                                    padding=ft.Padding.symmetric(
                                                        horizontal=8, vertical=4
                                                    ),
                                                    border_radius=999,
                                                    bgcolor=ft.Colors.with_opacity(0.10, color),
                                                ),
                                            ],
                                            spacing=8,
                                            wrap=True,
                                        ),
                                        ft.Row(
                                            [
                                                build_meta_chip(
                                                    time_str,
                                                    color=hpe.TEXT_SECONDARY,
                                                    icon=ft.Icons.SCHEDULE,
                                                ),
                                                *outputs,
                                            ],
                                            spacing=8,
                                            wrap=True,
                                            run_spacing=8,
                                        ),
                                        ft.Text(
                                            details,
                                            size=11,
                                            color=hpe.TEXT_SECONDARY,
                                            max_lines=2,
                                            overflow=ft.TextOverflow.ELLIPSIS,
                                            tooltip=details if status == "Error" else None,
                                        ),
                                    ],
                                    spacing=6,
                                    expand=True,
                                ),
                            ],
                            spacing=12,
                            vertical_alignment=ft.CrossAxisAlignment.CENTER,
                        ),
                        col={
                            ft.ResponsiveRowBreakpoint.XS: 12,
                            ft.ResponsiveRowBreakpoint.MD: 12,
                            ft.ResponsiveRowBreakpoint.LG: 9,
                        },
                    ),
                    ft.Container(
                        content=actions,
                        alignment=ft.Alignment.CENTER_RIGHT,
                        col={
                            ft.ResponsiveRowBreakpoint.XS: 12,
                            ft.ResponsiveRowBreakpoint.MD: 12,
                            ft.ResponsiveRowBreakpoint.LG: 3,
                        },
                    ),
                ],
                columns=12,
                breakpoints=DASHBOARD_BREAKPOINTS,
                spacing={
                    ft.ResponsiveRowBreakpoint.XS: 10,
                    ft.ResponsiveRowBreakpoint.MD: 12,
                    ft.ResponsiveRowBreakpoint.LG: 14,
                },
                run_spacing=10,
            ),
            padding=ft.Padding.symmetric(horizontal=14, vertical=12),
            border_radius=16,
            bgcolor=ft.Colors.with_opacity(0.05, hpe.WHITE),
            border=ft.border.all(1, ft.Colors.with_opacity(0.10, hpe.WHITE)),
        )

    def _confirm_delete_entry(self, entry_id: str):
        """Confirm before deleting a history entry."""
        if not entry_id:
            return

        def handle_delete():
            if delete_history_entry(entry_id):
                audit_event("history_delete", "success", details={"history_entry_id": entry_id})
                self._set_local_status("History entry deleted", "success")
                self.state.notify_history_update()
            else:
                audit_event("history_delete", "failure", details={"history_entry_id": entry_id})
                self._set_local_status("Could not delete history entry", "error")
                self._page.update()

        show_confirm_dialog(
            self._page,
            "Delete History Entry",
            "Delete this execution record from local history?",
            handle_delete,
            confirm_text="Delete entry",
        )
