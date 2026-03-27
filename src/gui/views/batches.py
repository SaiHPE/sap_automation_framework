"""
Batches view - Create and manage transaction batches with scheduling.
"""

from datetime import time
import logging
from typing import List

import flet as ft

from src.gui import hpe_colors as hpe
from src.gui.components.common import (
    InlineStatus,
    apply_panel_style,
    build_action_content,
    build_empty_state,
    build_section_header,
    set_action_button_busy,
    show_confirm_dialog,
)
from src.gui.layout import DESKTOP_BREAKPOINTS
from src.transactions.registry import SUPPORTED_TRANSACTIONS

logger = logging.getLogger(__name__)

AVAILABLE_TRANSACTIONS = [(item.code, item.label) for item in SUPPORTED_TRANSACTIONS]


class BatchesView(ft.Container):
    """Full-page view for managing transaction batches."""

    def __init__(self, app_page: ft.Page, state):
        super().__init__()
        self._page = app_page
        self.state = state
        self._schedule_times: List[str] = []
        self._current_batch_name = None
        self._build()

    def _build(self):
        """Build the batches view UI."""
        self.batch_list = ft.ListView(
            expand=True,
            spacing=10,
            padding=0,
        )

        self.add_batch_btn = ft.ElevatedButton(
            content=ft.Row(
                [
                    ft.Icon(ft.Icons.ADD, size=18),
                    ft.Text("New Batch"),
                ],
                spacing=6,
                tight=True,
            ),
            on_click=self._on_new_batch,
            style=ft.ButtonStyle(
                bgcolor=hpe.BLUE,
                color=hpe.WHITE,
                shape=ft.RoundedRectangleBorder(radius=12),
            ),
        )

        self.batch_name_field = ft.TextField(
            label="Batch Name",
            hint_text="e.g., Morning Health Check",
            expand=True,
        )

        self.tx_checkboxes = {}
        self.tx_column = ft.Column(spacing=10)
        for tcode, description in AVAILABLE_TRANSACTIONS:
            cb = ft.Checkbox(label=f"{tcode} - {description}", value=False)
            self.tx_checkboxes[tcode] = cb
            self.tx_column.controls.append(cb)

        self.schedule_enabled = ft.Switch(label="Enable daily schedule", value=False)

        self.add_time_btn = ft.ElevatedButton(
            content=ft.Row(
                [
                    ft.Icon(ft.Icons.ADD_ALARM, size=18),
                    ft.Text("Add Time"),
                ],
                spacing=6,
                tight=True,
            ),
            on_click=self._show_time_picker,
            style=ft.ButtonStyle(
                bgcolor=hpe.CARBON,
                color=hpe.WHITE,
                shape=ft.RoundedRectangleBorder(radius=12),
            ),
        )

        self.times_chips_row = ft.Row(
            spacing=8,
            wrap=True,
        )

        self.schedule_summary = ft.Text(
            "No times scheduled",
            size=12,
            color=hpe.TEXT_SECONDARY,
        )

        self.save_btn = ft.ElevatedButton(
            content=ft.Row(
                [
                    ft.Icon(ft.Icons.SAVE_OUTLINED, size=18),
                    ft.Text("Save Batch"),
                ],
                spacing=6,
                tight=True,
            ),
            on_click=self._on_save_batch,
            style=ft.ButtonStyle(
                bgcolor=hpe.HPE_GREEN,
                color=hpe.WHITE,
                shape=ft.RoundedRectangleBorder(radius=12),
            ),
        )

        self.run_now_btn = ft.OutlinedButton(
            content=build_action_content(ft.Icons.PLAY_ARROW, "Run Now"),
            on_click=self._on_run_batch,
            disabled=True,
        )

        self.delete_btn = ft.TextButton(
            "Delete Batch",
            icon=ft.Icons.DELETE_OUTLINE,
            on_click=self._on_delete_batch,
            visible=False,
        )

        self.status_surface = InlineStatus("Select a batch or create a new one.", "neutral")

        left_panel = ft.Container(
            content=ft.Column(
                [
                    build_section_header(
                        "Saved Batches",
                        "Select an existing batch or create a new one.",
                        actions=[self.add_batch_btn],
                    ),
                    self.batch_list,
                ],
                spacing=16,
                expand=True,
                tight=True,
            ),
            col={"sm": 12, "md": 4, "lg": 4},
        )
        apply_panel_style(left_panel, padding=18)

        editor_actions = ft.Row(
            [
                self.save_btn,
                self.run_now_btn,
                self.delete_btn,
            ],
            spacing=10,
            wrap=True,
        )

        right_panel = ft.Container(
            content=ft.Column(
                [
                    build_section_header(
                        "Batch Editor",
                        "Keep the batch logic and scheduler behavior unchanged while editing the presentation.",
                    ),
                    self.batch_name_field,
                    ft.Divider(height=10),
                    ft.Text("Transactions", size=14, weight=ft.FontWeight.W_600),
                    self.tx_column,
                    ft.Divider(height=10),
                    ft.ResponsiveRow(
                        controls=[
                            ft.Container(
                                content=self.schedule_enabled, col={"sm": 12, "md": 7, "lg": 7}
                            ),
                            ft.Container(
                                content=ft.Row(
                                    [self.add_time_btn],
                                    alignment=ft.MainAxisAlignment.END,
                                ),
                                col={"sm": 12, "md": 5, "lg": 5},
                            ),
                        ],
                        columns=12,
                        breakpoints=DESKTOP_BREAKPOINTS,
                        spacing=12,
                        run_spacing=10,
                    ),
                    self.times_chips_row,
                    self.schedule_summary,
                    ft.Divider(height=10),
                    editor_actions,
                    self.status_surface,
                ],
                spacing=14,
                scroll=ft.ScrollMode.AUTO,
                expand=True,
                tight=True,
            ),
            col={"sm": 12, "md": 8, "lg": 8},
        )
        apply_panel_style(right_panel, padding=20)

        self.content = ft.ResponsiveRow(
            controls=[left_panel, right_panel],
            columns=12,
            breakpoints=DESKTOP_BREAKPOINTS,
            spacing=18,
            run_spacing=18,
        )

        self.expand = False
        self.padding = 0

        self._refresh_batch_list()

    def _set_editor_status(self, message: str, tone: str):
        """Update local editor feedback and footer status."""
        palette = {
            "neutral": hpe.TEXT_SECONDARY,
            "info": hpe.CYAN,
            "success": hpe.HPE_GREEN,
            "warning": hpe.WARNING,
            "error": hpe.ERROR,
        }
        self.status_surface.set_state(message, tone)
        self.state.set_status(message, palette.get(tone, hpe.TEXT_SECONDARY))

    def _show_time_picker(self, e):
        """Show native Flet TimePicker dialog."""
        picker = ft.TimePicker(
            value=time(8, 0),
            on_change=self._on_time_selected,
            on_dismiss=lambda e: None,
        )
        self._page.overlay.append(picker)
        picker.open = True
        self._page.update()

    def _on_time_selected(self, e):
        """Handle time selection from picker."""
        if e.control.value:
            time_str = e.control.value.strftime("%H:%M")
            if time_str not in self._schedule_times:
                self._schedule_times.append(time_str)
                self._schedule_times.sort()
                self._update_time_chips()
                self._set_editor_status(f"Added schedule time {time_str}", "info")
                self._page.update()

    def _remove_time(self, time_str: str):
        """Remove a time from the schedule."""
        if time_str in self._schedule_times:
            self._schedule_times.remove(time_str)
            self._update_time_chips()
            self._set_editor_status(f"Removed schedule time {time_str}", "info")
            self._page.update()

    def _update_time_chips(self):
        """Update the visual chips for scheduled times."""
        self.times_chips_row.controls.clear()

        for t in self._schedule_times:
            chip = ft.Chip(
                label=ft.Text(t),
                leading=ft.Icon(ft.Icons.ACCESS_TIME, size=14),
                on_delete=lambda e, time=t: self._remove_time(time),
                delete_icon_tooltip="Remove",
            )
            self.times_chips_row.controls.append(chip)

        if self._schedule_times:
            self.schedule_summary.value = f"Runs {len(self._schedule_times)} time(s) per day"
            self.schedule_summary.color = hpe.HPE_GREEN
        else:
            self.schedule_summary.value = "No times scheduled"
            self.schedule_summary.color = hpe.TEXT_SECONDARY

    def _refresh_batch_list(self):
        """Refresh the list of saved batches."""
        from src.config.batches import load_batches
        from src.services.scheduler import get_next_run_time

        batches = load_batches()
        self.batch_list.controls.clear()

        if not batches:
            self.batch_list.controls.append(
                build_empty_state(
                    ft.Icons.SCHEDULE_SEND_OUTLINED,
                    "No batches created",
                    "Create a batch to group SM50, SM51, ST06, and DB02 runs into a saved schedule.",
                )
            )
        else:
            for batch in batches:
                next_run = (
                    get_next_run_time(batch.name)
                    if batch.schedule_times and batch.enabled
                    else "Manual"
                )
                selected = batch.name == self._current_batch_name
                tile = ft.Container(
                    content=ft.Column(
                        [
                            ft.Row(
                                [
                                    ft.Text(
                                        batch.name, size=14, weight=ft.FontWeight.W_600, expand=True
                                    ),
                                    ft.Icon(
                                        ft.Icons.CHECK_CIRCLE,
                                        size=16,
                                        color=hpe.HPE_GREEN,
                                        visible=selected,
                                    ),
                                ],
                                spacing=8,
                                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                            ),
                            ft.Text(
                                f"{len(batch.transactions)} transaction(s) | {'Scheduled' if batch.enabled and batch.schedule_times else 'Manual'}",
                                size=12,
                                color=hpe.TEXT_SECONDARY,
                            ),
                            ft.Text(f"Next run: {next_run}", size=11, color=hpe.CYAN),
                        ],
                        spacing=5,
                    ),
                    padding=ft.Padding.all(14),
                    border_radius=16,
                    bgcolor=ft.Colors.with_opacity(
                        0.12 if selected else 0.05, hpe.HPE_GREEN if selected else hpe.WHITE
                    ),
                    border=ft.border.all(
                        1,
                        ft.Colors.with_opacity(0.24, hpe.HPE_GREEN if selected else hpe.WHITE),
                    ),
                    on_click=lambda e, b=batch: self._load_batch(b),
                    on_hover=lambda e: self._on_tile_hover(e, selected),
                )
                self.batch_list.controls.append(tile)

        self._page.update()

    def _on_tile_hover(self, e, selected: bool):
        """Handle hover effect on batch tiles."""
        if selected:
            return
        e.control.bgcolor = (
            ft.Colors.with_opacity(0.09, hpe.WHITE)
            if e.data == "true"
            else ft.Colors.with_opacity(0.05, hpe.WHITE)
        )
        e.control.update()

    def _load_batch(self, batch):
        """Load a batch into the editor."""
        self._current_batch_name = batch.name
        self.batch_name_field.value = batch.name

        for tcode, cb in self.tx_checkboxes.items():
            cb.value = tcode in batch.transactions

        self.schedule_enabled.value = batch.enabled
        self._schedule_times = list(batch.schedule_times)
        self._update_time_chips()

        self.delete_btn.visible = True
        self.run_now_btn.disabled = False

        self._set_editor_status(f"Editing batch '{batch.name}'", "info")
        self._refresh_batch_list()
        self._page.update()

    def _on_new_batch(self, e):
        """Clear editor for new batch."""
        self._current_batch_name = None
        self.batch_name_field.value = ""

        for cb in self.tx_checkboxes.values():
            cb.value = False

        self.schedule_enabled.value = False
        self._schedule_times.clear()
        self._update_time_chips()

        self.delete_btn.visible = False
        self.run_now_btn.disabled = True

        self._set_editor_status("Creating a new batch", "neutral")
        self._refresh_batch_list()
        self._page.update()

    def _on_save_batch(self, e):
        """Save the current batch."""
        from src.config.batches import Batch, add_or_update_batch
        from src.services.scheduler import schedule_batch, unschedule_batch

        name = self.batch_name_field.value.strip()
        if not name:
            self._set_editor_status("Enter a batch name", "error")
            self._page.update()
            return

        transactions = [tcode for tcode, cb in self.tx_checkboxes.items() if cb.value]
        if not transactions:
            self._set_editor_status("Select at least one transaction", "error")
            self._page.update()
            return

        batch = Batch(
            name=name,
            transactions=transactions,
            schedule_times=list(self._schedule_times),
            enabled=self.schedule_enabled.value,
        )

        if add_or_update_batch(batch):
            if batch.schedule_times and batch.enabled:
                schedule_batch(name, batch.schedule_times)
            else:
                unschedule_batch(name)

            self._current_batch_name = name
            self.delete_btn.visible = True
            self.run_now_btn.disabled = False
            self._set_editor_status(f"Batch '{name}' saved", "success")
            self._refresh_batch_list()
        else:
            self._set_editor_status("Failed to save batch", "error")

        self._page.update()

    def _on_delete_batch(self, e):
        """Delete the current batch."""
        from src.config.batches import delete_batch
        from src.services.scheduler import unschedule_batch

        if not self._current_batch_name:
            return

        name = self._current_batch_name

        def handle_delete():
            unschedule_batch(name)
            delete_batch(name)
            self._on_new_batch(None)
            self._refresh_batch_list()
            self._set_editor_status(f"Deleted batch '{name}'", "success")
            self._page.update()

        show_confirm_dialog(
            self._page,
            "Delete Batch",
            f"Delete batch '{name}' from saved schedules?",
            handle_delete,
            confirm_text="Delete batch",
        )

    def _set_run_now_busy(self, busy: bool):
        """Reflect immediate progress when a batch run is starting."""
        set_action_button_busy(
            self.run_now_btn,
            busy=busy,
            icon=ft.Icons.PLAY_ARROW,
            label="Run Now",
            busy_label="Running batch...",
        )

    def _on_run_batch(self, e):
        """Run the current batch immediately."""
        if not self._current_batch_name:
            self._set_editor_status("No batch selected", "error")
            self._page.update()
            return

        name = self._current_batch_name
        logger.info(f"Run Now clicked for batch: {name}")

        self._set_editor_status(f"Running batch '{name}'...", "info")
        self.state.show_progress(True)
        self._set_run_now_busy(True)
        self._page.update()

        import threading

        def run_batch_thread():
            try:
                from src.services.batch_runner import run_batch

                logger.info(f"Starting batch runner for: {name}")
                selected_connection = (
                    self.state.active_connection if self.state.sap_connected else None
                )
                result = run_batch(
                    name,
                    session=None,
                    selected_connection=selected_connection,
                    trigger_mode="manual",
                    audit_session_id=self.state.audit_session_id,
                )
                logger.info(f"Batch completed with status: {result.status}")

                if result.status == "success":
                    pdf_summary = f" PDF: {result.pdf_path}" if result.pdf_path else ""
                    self._set_editor_status(
                        f"Batch completed successfully.{pdf_summary}", "success"
                    )
                elif result.status == "partial":
                    self._set_editor_status("Batch completed with some errors", "warning")
                else:
                    self._set_editor_status(
                        f"Batch failed: {result.error or 'Unknown error'}", "error"
                    )

            except Exception as ex:
                logger.exception(f"Error running batch: {ex}")
                self._set_editor_status(f"Error: {str(ex)}", "error")
            finally:
                self.state.show_progress(False)
                self._set_run_now_busy(False)
                self.run_now_btn.disabled = not bool(self._current_batch_name)
                self._page.update()

        thread = threading.Thread(target=run_batch_thread, daemon=True)
        thread.start()
