"""
History view - Execution history section.
"""
import flet as ft
from datetime import datetime
import logging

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
        
        # Register for history updates
        self.state.on_history_update(self.refresh)
    
    def _build(self):
        """Build the history view UI."""
        
        # Header
        self.header = ft.Row([
            ft.Text("Execution History", size=14, weight=ft.FontWeight.W_500),
            ft.IconButton(
                icon=ft.Icons.REFRESH,
                icon_size=20,
                tooltip="Refresh history",
                on_click=lambda e: self.refresh()
            ),
        ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN)
        
        # History list
        self.history_list = ft.ListView(
            expand=True,
            spacing=2,
            height=200,
        )
        
        # Layout
        self.content = ft.Column([
            self.header,
            self.history_list,
        ], spacing=10)
        
        self.padding = 15
        self.bgcolor = ft.Colors.with_opacity(0.05, ft.Colors.WHITE)
        self.border_radius = 10
        self.expand = True
        
        # Initial load
        self.refresh()
    
    def refresh(self):
        """Refresh history list."""
        history = load_history()
        self.state.history = history
        
        self.history_list.controls.clear()
        
        if not history:
            self.history_list.controls.append(
                ft.Text("No history", size=12, color=ft.Colors.GREY_400)
            )
        else:
            for entry in history[:20]:  # Show last 20
                self.history_list.controls.append(
                    self._create_history_row(entry)
                )
        
        self._page.update()
    
    def _create_history_row(self, entry: dict) -> ft.Control:
        """Create a history entry row."""
        # Parse timestamp
        try:
            ts = datetime.fromisoformat(entry.get('timestamp', ''))
            time_str = ts.strftime("%m/%d %H:%M")
        except:
            time_str = "Unknown"
        
        # Status indicator
        status = entry.get('status', 'Unknown')
        if status == "Success":
            icon = ft.Icons.CHECK_CIRCLE
            color = ft.Colors.GREEN_400
        elif status == "Error":
            icon = ft.Icons.ERROR
            color = ft.Colors.RED_400
        else:
            icon = ft.Icons.INFO
            color = ft.Colors.GREY_400
        
        tcode = entry.get('transaction', '?')
        
        return ft.Container(
            content=ft.Row([
                ft.Icon(icon, color=color, size=16),
                ft.Text(tcode, size=11, weight=ft.FontWeight.W_500, width=50),
                ft.Text(time_str, size=10, color=ft.Colors.GREY_400),
                ft.Container(expand=True),
                ft.IconButton(
                    icon=ft.Icons.DELETE_OUTLINE,
                    icon_size=16,
                    tooltip="Delete history entry",
                    on_click=lambda e, entry_id=entry.get("id", ""): self._delete_entry(entry_id),
                ),
            ], spacing=8),
            padding=ft.Padding(8, 4, 8, 4),
            border_radius=5,
            tooltip=entry.get('error', '') if status == "Error" else 
                    f"Excel: {entry.get('excel', '-')}" if entry.get('excel') else None,
            on_hover=lambda e: self._on_hover(e),
        )
    
    def _on_hover(self, e):
        """Handle hover effect."""
        e.control.bgcolor = ft.Colors.WHITE10 if e.data == "true" else None
        e.control.update()

    def _delete_entry(self, entry_id: str):
        """Delete a history entry."""
        if not entry_id:
            return
        if delete_history_entry(entry_id):
            audit_event("history_delete", entry_id, "success")
            self.state.set_status("History entry deleted", ft.Colors.GREEN_400)
            self.refresh()
        else:
            audit_event("history_delete", entry_id, "failure")
            self.state.set_status("Could not delete history entry", ft.Colors.RED_400)
            self._page.update()
