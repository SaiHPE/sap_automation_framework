"""
Batches view - Create and manage transaction batches with scheduling.
Simplified UX with native TimePicker and time chips.
"""
import flet as ft
from typing import List
from datetime import time
import logging
from src.gui import hpe_colors as hpe

logger = logging.getLogger(__name__)

# Only transactions that are actually implemented
AVAILABLE_TRANSACTIONS = [
    ("SM50", "Work Process Overview"),
    ("SM51", "Application Server Overview"),
]


class BatchesView(ft.Container):
    """Full-page view for managing transaction batches."""
    
    def __init__(self, app_page: ft.Page, state):
        super().__init__()
        self._page = app_page
        self.state = state
        self._schedule_times: List[str] = []  # List of scheduled times like ["08:30", "14:00"]
        self._current_batch_name = None
        self._build()
    
    def _build(self):
        """Build the batches view UI."""
        
        # Left panel: Batch list
        self.batch_list = ft.ListView(
            expand=True,
            spacing=5,
            padding=10,
        )
        
        self.add_batch_btn = ft.ElevatedButton(
            content=ft.Row([
                ft.Icon(ft.Icons.ADD, size=18),
                ft.Text("New Batch"),
            ], spacing=5, tight=True),
            on_click=self._on_new_batch,
            style=ft.ButtonStyle(
                bgcolor=ft.Colors.BLUE_700,
                color=ft.Colors.WHITE
            )
        )
        
        left_panel = ft.Container(
            content=ft.Column([
                ft.Text("Saved Batches", size=16, weight=ft.FontWeight.W_500),
                ft.Divider(height=5),
                self.batch_list,
                self.add_batch_btn,
            ], spacing=10, expand=True),
            width=280,
            padding=15,
            bgcolor=ft.Colors.with_opacity(0.05, ft.Colors.WHITE),
            border_radius=10,
        )
        
        # Right panel: Batch editor
        self.batch_name_field = ft.TextField(
            label="Batch Name",
            width=300,
            hint_text="e.g., Morning Health Check"
        )
        
        # Transaction checkboxes
        self.tx_checkboxes = {}
        self.tx_column = ft.Column(spacing=5)
        for tcode, description in AVAILABLE_TRANSACTIONS:
            cb = ft.Checkbox(label=f"{tcode} - {description}", value=False)
            self.tx_checkboxes[tcode] = cb
            self.tx_column.controls.append(cb)
        
        # Schedule controls - simplified
        self.schedule_enabled = ft.Switch(label="Enable Schedule", value=False)
        
        # Add time button
        self.add_time_btn = ft.ElevatedButton(
            content=ft.Row([
                ft.Icon(ft.Icons.ADD_ALARM, size=18),
                ft.Text("Add Time"),
            ], spacing=5, tight=True),
            on_click=self._show_time_picker,
            style=ft.ButtonStyle(
                bgcolor=ft.Colors.BLUE_600,
                color=ft.Colors.WHITE
            )
        )
        
        # Container for schedule time chips
        self.times_chips_row = ft.Row(
            spacing=8,
            wrap=True,
        )
        
        # Schedule summary text
        self.schedule_summary = ft.Text(
            "No times scheduled", 
            size=12, 
            color=ft.Colors.GREY_400,
            italic=True
        )
        
        # Schedule section
        self.schedule_section = ft.Container(
            content=ft.Column([
                ft.Row([
                    self.schedule_enabled,
                ], spacing=15),
                ft.Container(height=5),
                ft.Row([
                    ft.Text("Run at:", size=13),
                    self.add_time_btn,
                ], spacing=10),
                ft.Container(height=10),
                self.times_chips_row,
                self.schedule_summary,
            ], spacing=5),
            padding=ft.padding.only(top=5),
        )
        
        # Action buttons
        self.save_btn = ft.ElevatedButton(
            content=ft.Row([
                ft.Icon(ft.Icons.SAVE, size=18),
                ft.Text("Save Batch"),
            ], spacing=5, tight=True),
            on_click=self._on_save_batch,
            style=ft.ButtonStyle(
                bgcolor=hpe.HPE_GREEN,
                color=hpe.WHITE
            )
        )
        
        self.run_now_btn = ft.ElevatedButton(
            content=ft.Row([
                ft.Icon(ft.Icons.PLAY_ARROW, size=18),
                ft.Text("Run Now"),
            ], spacing=5, tight=True),
            on_click=self._on_run_batch,
            disabled=True,
            style=ft.ButtonStyle(
                bgcolor=hpe.JADE_GREEN,
                color=hpe.WHITE
            )
        )
        
        self.delete_btn = ft.IconButton(
            icon=ft.Icons.DELETE,
            icon_color=hpe.ERROR,
            tooltip="Delete Batch",
            on_click=self._on_delete_batch,
            visible=False,
        )
        
        # Status text
        self.status_text = ft.Text("", size=12, color=ft.Colors.GREY_400)
        
        right_panel = ft.Container(
            content=ft.Column([
                ft.Row([
                    ft.Text("Batch Editor", size=16, weight=ft.FontWeight.W_500),
                    self.delete_btn,
                ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
                ft.Divider(height=5),
                
                self.batch_name_field,
                ft.Container(height=10),
                
                ft.Text("Transactions to Run:", size=13, weight=ft.FontWeight.W_500),
                self.tx_column,
                ft.Container(height=15),
                
                ft.Text("Schedule:", size=13, weight=ft.FontWeight.W_500),
                self.schedule_section,
                ft.Container(height=15),
                
                ft.Row([
                    self.save_btn,
                    self.run_now_btn,
                ], spacing=15),
                
                self.status_text,
            ], spacing=8, scroll=ft.ScrollMode.AUTO),
            expand=True,
            padding=15,
            bgcolor=ft.Colors.with_opacity(0.05, ft.Colors.WHITE),
            border_radius=10,
        )
        
        # Main layout
        self.content = ft.Row([
            left_panel,
            ft.VerticalDivider(width=15),
            right_panel,
        ], expand=True, spacing=0)
        
        self.padding = 15
        self.expand = True
        
        # Initial load
        self._refresh_batch_list()
    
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
                self._page.update()
    
    def _remove_time(self, time_str: str):
        """Remove a time from the schedule."""
        if time_str in self._schedule_times:
            self._schedule_times.remove(time_str)
            self._update_time_chips()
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
        
        # Update summary
        if self._schedule_times:
            self.schedule_summary.value = f"Will run {len(self._schedule_times)} time(s) daily"
            self.schedule_summary.color = ft.Colors.GREEN_400
        else:
            self.schedule_summary.value = "No times scheduled"
            self.schedule_summary.color = ft.Colors.GREY_400
    
    def _refresh_batch_list(self):
        """Refresh the list of saved batches."""
        from src.config.batches import load_batches
        from src.services.scheduler import get_next_run_time
        
        batches = load_batches()
        self.batch_list.controls.clear()
        
        if not batches:
            self.batch_list.controls.append(
                ft.Text("No batches created", size=12, color=ft.Colors.GREY_400)
            )
        else:
            for batch in batches:
                next_run = get_next_run_time(batch.name) if batch.schedule_times and batch.enabled else "Manual"
                
                tile = ft.Container(
                    content=ft.Column([
                        ft.Text(batch.name, weight=ft.FontWeight.W_500),
                        ft.Text(f"{len(batch.transactions)} transactions", size=11, color=ft.Colors.GREY_400),
                        ft.Text(f"Next: {next_run}", size=10, color=ft.Colors.BLUE_400),
                    ], spacing=2),
                    padding=10,
                    border_radius=8,
                    bgcolor=ft.Colors.with_opacity(0.1, ft.Colors.WHITE),
                    on_click=lambda e, b=batch: self._load_batch(b),
                    on_hover=lambda e: self._on_tile_hover(e),
                )
                self.batch_list.controls.append(tile)
        
        self._page.update()
    
    def _on_tile_hover(self, e):
        """Handle hover effect on batch tiles."""
        e.control.bgcolor = ft.Colors.with_opacity(0.2, ft.Colors.WHITE) if e.data == "true" else ft.Colors.with_opacity(0.1, ft.Colors.WHITE)
        e.control.update()
    
    def _load_batch(self, batch):
        """Load a batch into the editor."""
        self._current_batch_name = batch.name
        self.batch_name_field.value = batch.name
        
        # Set checkboxes
        for tcode, cb in self.tx_checkboxes.items():
            cb.value = tcode in batch.transactions
        
        # Schedule - now using schedule_times list directly
        self.schedule_enabled.value = batch.enabled
        self._schedule_times = list(batch.schedule_times)  # Copy the list
        self._update_time_chips()
        
        self.delete_btn.visible = True
        self.run_now_btn.disabled = False
        
        self.status_text.value = f"Editing: {batch.name}"
        self.status_text.color = ft.Colors.GREY_400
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
        
        self.status_text.value = "Creating new batch"
        self.status_text.color = ft.Colors.GREY_400
        self._page.update()
    
    def _on_save_batch(self, e):
        """Save the current batch."""
        from src.config.batches import Batch, add_or_update_batch
        from src.services.scheduler import schedule_batch, unschedule_batch
        
        name = self.batch_name_field.value.strip()
        if not name:
            self.status_text.value = "Enter a batch name"
            self.status_text.color = ft.Colors.RED_400
            self._page.update()
            return
        
        # Get selected transactions
        transactions = [tcode for tcode, cb in self.tx_checkboxes.items() if cb.value]
        if not transactions:
            self.status_text.value = "Select at least one transaction"
            self.status_text.color = ft.Colors.RED_400
            self._page.update()
            return
        
        # Create batch with schedule_times list
        batch = Batch(
            name=name,
            transactions=transactions,
            schedule_times=list(self._schedule_times),  # Save all times
            enabled=self.schedule_enabled.value,
        )
        
        if add_or_update_batch(batch):
            # Update scheduler
            if batch.schedule_times and batch.enabled:
                schedule_batch(name, batch.schedule_times)
            else:
                unschedule_batch(name)
            
            self._current_batch_name = name
            self.delete_btn.visible = True
            self.run_now_btn.disabled = False
            
            self.status_text.value = f"✓ Batch '{name}' saved"
            self.status_text.color = ft.Colors.GREEN_400
            
            self._refresh_batch_list()
        else:
            self.status_text.value = "Failed to save batch"
            self.status_text.color = ft.Colors.RED_400
        
        self._page.update()
    
    def _on_delete_batch(self, e):
        """Delete the current batch."""
        from src.config.batches import delete_batch
        from src.services.scheduler import unschedule_batch
        
        if not self._current_batch_name:
            return
        
        name = self._current_batch_name
        
        # Confirm delete
        def on_confirm(e):
            unschedule_batch(name)
            delete_batch(name)
            self._on_new_batch(None)
            self._refresh_batch_list()
            dialog.open = False
            self._page.update()
        
        def on_cancel(e):
            dialog.open = False
            self._page.update()
        
        dialog = ft.AlertDialog(
            title=ft.Text("Delete Batch"),
            content=ft.Text(f"Are you sure you want to delete '{name}'?"),
            actions=[
                ft.TextButton(content=ft.Text("Cancel"), on_click=on_cancel),
                ft.TextButton(content=ft.Text("Delete", color=ft.Colors.RED_400), on_click=on_confirm),
            ],
        )
        
        self._page.overlay.append(dialog)
        dialog.open = True
        self._page.update()
    
    def _on_run_batch(self, e):
        """Run the current batch immediately."""
        if not self._current_batch_name:
            self.status_text.value = "No batch selected"
            self.status_text.color = ft.Colors.RED_400
            self._page.update()
            return
        
        name = self._current_batch_name
        logger.info(f"Run Now clicked for batch: {name}")
        
        self.status_text.value = f"Running batch '{name}'..."
        self.status_text.color = ft.Colors.BLUE_400
        self.run_now_btn.disabled = True
        self._page.update()
        
        # Run in background
        import threading
        
        def run_batch_thread():
            try:
                from src.services.batch_runner import run_batch
                
                logger.info(f"Starting batch runner for: {name}")
                selected_connection = self.state.active_connection if self.state.sap_connected else None
                result = run_batch(name, session=None, selected_connection=selected_connection)
                logger.info(f"Batch completed with status: {result.status}")
                
                # Update UI on completion
                if result.status == "success":
                    self.status_text.value = f"✓ Batch completed - PDF: {result.pdf_path}"
                    self.status_text.color = ft.Colors.GREEN_400
                elif result.status == "partial":
                    self.status_text.value = f"⚠ Batch completed with errors"
                    self.status_text.color = ft.Colors.AMBER_400
                else:
                    self.status_text.value = f"✗ Batch failed: {result.error or 'Unknown error'}"
                    self.status_text.color = ft.Colors.RED_400
                
            except Exception as ex:
                logger.exception(f"Error running batch: {ex}")
                self.status_text.value = f"✗ Error: {str(ex)}"
                self.status_text.color = ft.Colors.RED_400
            finally:
                self.run_now_btn.disabled = False
                self._page.update()
        
        thread = threading.Thread(target=run_batch_thread, daemon=True)
        thread.start()

