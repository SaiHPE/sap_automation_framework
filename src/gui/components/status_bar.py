"""
Status bar component.
"""
import flet as ft
from src.gui import hpe_colors as hpe
from src.utils.constants import APP_VERSION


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
        status_label = ft.Container(
            content=ft.Text(
                value="STATUS",
                size=10,
                weight=ft.FontWeight.W_600,
                color=hpe.TEXT_SECONDARY,
            ),
            padding=ft.Padding.symmetric(horizontal=10, vertical=6),
            border_radius=999,
            bgcolor=ft.Colors.with_opacity(0.08, hpe.WHITE),
        )

        self.status_text = ft.Text(
            value="Ready",
            size=12,
            color=hpe.TEXT_SECONDARY,
            expand=True,
        )

        self.progress_ring = ft.ProgressRing(
            width=16,
            height=16,
            stroke_width=2,
            visible=False,
        )

        self.version_text = ft.Text(
            value=f"v{APP_VERSION}",
            size=10,
            color=hpe.TEXT_MUTED,
        )

        self.content = ft.Row(
            [
                status_label,
                self.progress_ring,
                self.status_text,
                self.version_text,
            ],
            spacing=12,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
        )

        self.padding = ft.Padding.symmetric(horizontal=18, vertical=10)
        self.bgcolor = hpe.CHARCOAL
        self.border = ft.border.only(top=ft.BorderSide(1, ft.Colors.with_opacity(0.08, hpe.WHITE)))
