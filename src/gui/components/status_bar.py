"""
Status bar component.
"""
import flet as ft
from src.gui import hpe_colors as hpe


class StatusBar(ft.Container):
    """Bottom status bar with status text and progress indicator."""
    
    def __init__(self, app_page: ft.Page, state):
        super().__init__()
        self._page = app_page
        self.state = state
        self._build()
        
        # Register with state
        self.state.status_text = self.status_text
        self.state.progress_bar = self.progress_ring
    
    def _build(self):
        """Build the status bar UI."""
        
        self.status_text = ft.Text(
            value="Ready",
            size=12,
            color=ft.Colors.GREY_400
        )
        
        self.progress_ring = ft.ProgressRing(
            width=16,
            height=16,
            stroke_width=2,
            visible=False,
        )
        
        # Version info
        self.version_text = ft.Text(
            value="SAP Automation v3.0",
            size=10,
            color=ft.Colors.GREY_600
        )
        
        self.content = ft.Row([
            self.progress_ring,
            self.status_text,
            ft.Container(expand=True),
            self.version_text,
        ], spacing=10)
        
        self.padding = ft.Padding(15, 8, 15, 8)
        self.bgcolor = hpe.CHARCOAL
