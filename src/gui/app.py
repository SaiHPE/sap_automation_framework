"""
SAP Automation v3.0 - Main GUI Application
Clean modular design with separate views.
"""
import atexit
import flet as ft
import logging
import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

# Import views and state
from src.config.settings import load_settings
from src.gui.state import create_initial_state
from src.gui.views.connection import ConnectionView
from src.gui.views.transaction import TransactionView
from src.gui.views.files import FilesView
from src.gui.views.history import HistoryView
from src.gui.views.batches import BatchesView
from src.gui.views.settings import SettingsView
from src.gui.components.status_bar import StatusBar
from src.gui import hpe_colors as hpe
from src.utils.audit import audit_event
from src.utils.logging_config import setup_logging

settings = load_settings()
logger = setup_logging(__name__, settings=settings, console=True)


def _audit_shutdown():
    """Emit an application shutdown audit event."""
    audit_event("app_stop", "application", "success")


atexit.register(_audit_shutdown)


def main(page: ft.Page):
    """Main Flet application entry point."""
    
    # Page configuration
    page.title = "SAP Automation v3.0 - HPE"
    page.theme_mode = ft.ThemeMode.DARK
    page.padding = 0
    page.spacing = 0
    page.window.width = 1100
    page.window.height = 750
    page.window.min_width = 900
    page.window.min_height = 650
    
    # HPE Brand Theme
    page.theme = ft.Theme(
        color_scheme=ft.ColorScheme(
            primary=hpe.HPE_GREEN,
            on_primary=hpe.WHITE,
            primary_container=hpe.JADE_GREEN,
            on_primary_container=hpe.WHITE,
            secondary=hpe.JADE_GREEN,
            on_secondary=hpe.WHITE,
            secondary_container=hpe.MINT_GREEN,
            tertiary=hpe.CYAN,
            error=hpe.ERROR,
            on_error=hpe.WHITE,
            surface=hpe.MIDNIGHT,
            on_surface=hpe.WHITE,
            on_surface_variant=hpe.SLATE,
            outline=hpe.CARBON,
            outline_variant=hpe.DARK_CARBON,
            shadow=hpe.BLACK,
        ),
    )
    page.dark_theme = page.theme  # Same theme for dark mode
    page.bgcolor = hpe.MIDNIGHT
    
    # Initialize state
    state = create_initial_state()
    state.set_page(page)
    
    # Start scheduler (auto-resumes scheduled batches)
    try:
        from src.services.scheduler import start_scheduler
        start_scheduler()
        logger.info("Scheduler started - scheduled batches will auto-resume")
    except Exception as e:
        logger.warning(f"Failed to start scheduler: {e}")
    
    # Navigation rail state
    current_view = {"index": 0}
    
    # Create views
    connection_view = ConnectionView(page, state)
    transaction_view = TransactionView(page, state)
    files_view = FilesView(page, state)
    history_view = HistoryView(page, state)
    batches_view = BatchesView(page, state)
    settings_view = SettingsView(page, state)
    status_bar = StatusBar(page, state)
    
    # Main content area (Dashboard)
    main_content = ft.Container(
        content=ft.Column([
            connection_view,
            transaction_view,
            ft.Row([
                ft.Container(content=files_view, expand=True),
                ft.Container(content=history_view, expand=True),
            ], spacing=15, expand=True),
        ], spacing=15, scroll=ft.ScrollMode.AUTO),
        expand=True,
        padding=20,
    )
    
    # Batches content
    batches_content = ft.Container(
        content=batches_view,
        expand=True,
        padding=20,
    )
    
    # View container (switches based on nav selection)
    view_container = ft.Container(
        content=main_content,
        expand=True,
    )
    
    settings_content = ft.Container(
        content=settings_view,
        expand=True,
        padding=20,
    )
    
    def on_nav_change(e):
        """Handle navigation changes."""
        idx = e.control.selected_index
        current_view["index"] = idx
        
        if idx == 0:  # Dashboard
            view_container.content = main_content
        elif idx == 1:  # Batches
            view_container.content = batches_content
        elif idx == 2:  # Settings
            view_container.content = settings_content
        
        page.update()
    
    # Navigation rail
    nav_rail = ft.NavigationRail(
        selected_index=0,
        label_type=ft.NavigationRailLabelType.ALL,
        min_width=80,
        min_extended_width=180,
        destinations=[
            ft.NavigationRailDestination(
                icon=ft.Icons.DASHBOARD_OUTLINED,
                selected_icon=ft.Icons.DASHBOARD,
                label="Dashboard",
            ),
            ft.NavigationRailDestination(
                icon=ft.Icons.SCHEDULE_OUTLINED,
                selected_icon=ft.Icons.SCHEDULE,
                label="Batches",
            ),
            ft.NavigationRailDestination(
                icon=ft.Icons.SETTINGS_OUTLINED,
                selected_icon=ft.Icons.SETTINGS,
                label="Settings",
            ),
        ],
        on_change=on_nav_change,
        bgcolor=hpe.DARK_CARBON,
        indicator_color=hpe.HPE_GREEN,
    )
    
    # App layout
    page.add(
        ft.Column([
            # Header with HPE branding
            ft.Container(
                content=ft.Row([
                    ft.Icon(ft.Icons.TERMINAL, size=24, color=hpe.HPE_GREEN),
                    ft.Text("SAP Automation", size=20, weight=ft.FontWeight.W_600, color=hpe.WHITE),
                    ft.Container(expand=True),
                    ft.Text("HPE", size=14, weight=ft.FontWeight.W_500, color=hpe.JADE_GREEN),
                ], spacing=10),
                padding=ft.Padding(20, 15, 20, 15),
                bgcolor=hpe.CHARCOAL,
            ),
            # Body
            ft.Row([
                nav_rail,
                ft.VerticalDivider(width=1, color=hpe.CARBON),
                view_container,
            ], expand=True, spacing=0),
            # Footer
            status_bar,
        ], expand=True, spacing=0)
    )
    
    logger.info("SAP Automation GUI started")
    audit_event("app_start", "application", "success")

    if not state.keyring_status.get("available"):
        state.set_status(
            f"Keyring unavailable: {state.keyring_status.get('reason', 'Unknown reason')}",
            ft.Colors.AMBER_400,
        )
    elif not state.audit_status.get("available"):
        state.set_status(
            f"Windows Event Log unavailable: {state.audit_status.get('reason', 'Unknown reason')}",
            ft.Colors.AMBER_400,
        )


if __name__ == "__main__":
    ft.run(main)
