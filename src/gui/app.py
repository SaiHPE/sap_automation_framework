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
from src.gui.components.common import MetricTile
from src.gui.components.status_bar import StatusBar
from src.gui import hpe_colors as hpe
from src.gui.layout import (
    DASHBOARD_BREAKPOINTS,
    DASHBOARD_SPACING,
    MIN_WINDOW_HEIGHT,
    MIN_WINDOW_WIDTH,
    navigation_rail_settings,
    viewport_width,
)
from src.gui.theme import build_app_theme
from src.utils.audit import audit_event
from src.utils.logging_config import setup_logging
from src.utils.constants import APP_TITLE, APP_VERSION

settings = load_settings()
logger = setup_logging(__name__, settings=settings, console=True)


def _audit_shutdown():
    """Emit an application shutdown audit event."""
    audit_event("app_stop", "success")


atexit.register(_audit_shutdown)


def main(page: ft.Page):
    """Main Flet application entry point."""

    # Page configuration
    page.title = f"{APP_TITLE} v{APP_VERSION} - HPE"
    page.theme_mode = ft.ThemeMode.DARK
    page.padding = 0
    page.spacing = 0
    page.window.width = 1100
    page.window.height = 750
    page.window.min_width = MIN_WINDOW_WIDTH
    page.window.min_height = MIN_WINDOW_HEIGHT

    # HPE Brand Theme
    page.theme = build_app_theme()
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

    connection_metric = MetricTile("Connection")
    system_metric = MetricTile("Active System", accent=hpe.CYAN, icon=ft.Icons.DNS)
    profiles_metric = MetricTile(
        "Saved Profiles", accent=hpe.HPE_GREEN, icon=ft.Icons.BOOKMARK_BORDER
    )
    history_metric = MetricTile("Recent Runs", accent=hpe.WARNING, icon=ft.Icons.HISTORY_OUTLINED)

    summary_strip = ft.ResponsiveRow(
        controls=[
            ft.Container(
                content=connection_metric,
                col={
                    ft.ResponsiveRowBreakpoint.XS: 12,
                    ft.ResponsiveRowBreakpoint.MD: 6,
                    ft.ResponsiveRowBreakpoint.LG: 3,
                },
            ),
            ft.Container(
                content=system_metric,
                col={
                    ft.ResponsiveRowBreakpoint.XS: 12,
                    ft.ResponsiveRowBreakpoint.MD: 6,
                    ft.ResponsiveRowBreakpoint.LG: 3,
                },
            ),
            ft.Container(
                content=profiles_metric,
                col={
                    ft.ResponsiveRowBreakpoint.XS: 12,
                    ft.ResponsiveRowBreakpoint.MD: 6,
                    ft.ResponsiveRowBreakpoint.LG: 3,
                },
            ),
            ft.Container(
                content=history_metric,
                col={
                    ft.ResponsiveRowBreakpoint.XS: 12,
                    ft.ResponsiveRowBreakpoint.MD: 6,
                    ft.ResponsiveRowBreakpoint.LG: 3,
                },
            ),
        ],
        columns=12,
        breakpoints=DASHBOARD_BREAKPOINTS,
        spacing=DASHBOARD_SPACING,
        run_spacing=DASHBOARD_SPACING,
    )

    def sync_workspace_metrics():
        if state.sap_connected:
            connection_metric.set_state(
                value=state.current_user or "Connected",
                detail="SAP automation session is attached and ready.",
                accent=hpe.HPE_GREEN,
                icon=ft.Icons.LINK,
            )
        else:
            connection_metric.set_state(
                value="Disconnected",
                detail="Open SAP Logon and connect a scriptable session.",
                accent=hpe.ERROR,
                icon=ft.Icons.LINK_OFF,
            )

        active_connection = state.active_connection or {}
        if active_connection:
            system_metric.set_state(
                value=active_connection.get("name", "SAP system"),
                detail=f"Host: {active_connection.get('server', 'Unknown server')}",
                accent=hpe.CYAN,
                icon=ft.Icons.DNS,
            )
        else:
            system_metric.set_state(
                value="No active system",
                detail="Attach a SAP session to populate this workspace.",
                accent=hpe.CYAN,
                icon=ft.Icons.DNS,
            )

        profiles_metric.set_state(
            value=str(len(state.profiles)),
            detail="Saved connection profiles available locally.",
            accent=hpe.HPE_GREEN,
            icon=ft.Icons.BOOKMARK_BORDER,
        )

        if state.history:
            latest_entry = state.history[0]
            latest_tcode = latest_entry.get("transaction", "Run")
            latest_status = latest_entry.get("status", "Unknown")
            history_color = (
                hpe.HPE_GREEN
                if latest_status == "Success"
                else hpe.ERROR
                if latest_status == "Error"
                else hpe.WARNING
            )
            history_metric.set_state(
                value=str(len(state.history)),
                detail=f"Latest run: {latest_tcode} ({latest_status}).",
                accent=history_color,
                icon=ft.Icons.HISTORY_OUTLINED,
            )
        else:
            history_metric.set_state(
                value="0",
                detail="No execution history recorded yet.",
                accent=hpe.WARNING,
                icon=ft.Icons.HISTORY_OUTLINED,
            )

    connection_view.col = {
        ft.ResponsiveRowBreakpoint.XS: 12,
        ft.ResponsiveRowBreakpoint.MD: 12,
        ft.ResponsiveRowBreakpoint.LG: 7,
        ft.ResponsiveRowBreakpoint.XL: 7,
    }
    transaction_view.col = {
        ft.ResponsiveRowBreakpoint.XS: 12,
        ft.ResponsiveRowBreakpoint.MD: 12,
        ft.ResponsiveRowBreakpoint.LG: 5,
        ft.ResponsiveRowBreakpoint.XL: 5,
    }
    files_view.col = {
        ft.ResponsiveRowBreakpoint.XS: 12,
        ft.ResponsiveRowBreakpoint.MD: 12,
        ft.ResponsiveRowBreakpoint.LG: 7,
        ft.ResponsiveRowBreakpoint.XL: 8,
    }
    history_view.col = {
        ft.ResponsiveRowBreakpoint.XS: 12,
        ft.ResponsiveRowBreakpoint.MD: 12,
        ft.ResponsiveRowBreakpoint.LG: 5,
        ft.ResponsiveRowBreakpoint.XL: 4,
    }

    dashboard_grid = ft.ResponsiveRow(
        controls=[
            connection_view,
            transaction_view,
            files_view,
            history_view,
        ],
        columns=12,
        breakpoints=DASHBOARD_BREAKPOINTS,
        spacing=DASHBOARD_SPACING,
        run_spacing=DASHBOARD_SPACING,
    )

    # Main content area (Dashboard)
    main_content = ft.Container(
        content=ft.Column(
            [
                ft.Container(
                    content=ft.Column(
                        [
                            ft.Container(
                                content=ft.Text(
                                    "DESKTOP WORKSPACE",
                                    size=10,
                                    weight=ft.FontWeight.W_600,
                                    color=hpe.CYAN,
                                ),
                                padding=ft.Padding.symmetric(horizontal=10, vertical=6),
                                border_radius=999,
                                bgcolor=ft.Colors.with_opacity(0.10, hpe.CYAN),
                            ),
                            ft.Text("Operational Workspace", size=24, weight=ft.FontWeight.W_700),
                            ft.Text(
                                "Connection, transaction runs, exported files, and execution history in one desktop workspace.",
                                size=12,
                                color=hpe.TEXT_SECONDARY,
                            ),
                        ],
                        spacing=6,
                        tight=True,
                    ),
                    padding=ft.Padding.only(bottom=4),
                ),
                summary_strip,
                dashboard_grid,
            ],
            spacing=18,
            tight=True,
            scroll=ft.ScrollMode.AUTO,
        ),
        expand=True,
        padding=20,
    )

    # Batches content
    batches_content = ft.Container(
        content=ft.Column(
            [
                ft.Container(
                    content=ft.Column(
                        [
                            ft.Text("Batch Management", size=24, weight=ft.FontWeight.W_700),
                            ft.Text(
                                "Create, schedule, and execute monitoring batches without changing the existing batch logic.",
                                size=12,
                                color=hpe.TEXT_SECONDARY,
                            ),
                        ],
                        spacing=6,
                        tight=True,
                    ),
                    padding=ft.Padding.only(bottom=4),
                ),
                batches_view,
            ],
            spacing=18,
            tight=True,
            scroll=ft.ScrollMode.AUTO,
        ),
        expand=True,
        padding=ft.Padding.only(left=20, top=20, right=20, bottom=28),
    )

    # View container (switches based on nav selection)
    view_container = ft.Container(
        content=main_content,
        expand=True,
    )

    settings_content = ft.Container(
        content=ft.Column(
            [
                ft.Container(
                    content=ft.Column(
                        [
                            ft.Text("Application Settings", size=24, weight=ft.FontWeight.W_700),
                            ft.Text(
                                "Review storage, audit health, and retention controls for the desktop client.",
                                size=12,
                                color=hpe.TEXT_SECONDARY,
                            ),
                        ],
                        spacing=6,
                        tight=True,
                    ),
                    padding=ft.Padding.only(bottom=4),
                ),
                settings_view,
            ],
            spacing=18,
            tight=True,
            scroll=ft.ScrollMode.AUTO,
        ),
        expand=True,
        padding=ft.Padding.only(left=20, top=20, right=20, bottom=28),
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
        label_type=ft.NavigationRailLabelType.SELECTED,
        min_width=86,
        min_extended_width=228,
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
        group_alignment=-1.0,
    )

    header_support_text = ft.Text(
        "Desktop monitoring workspace",
        size=12,
        color=hpe.TEXT_SECONDARY,
    )

    def sync_shell_layout(_=None):
        width = viewport_width(page)
        rail_settings = navigation_rail_settings(width)
        nav_rail.extended = rail_settings["extended"]
        nav_rail.label_type = rail_settings["label_type"]
        nav_rail.min_width = rail_settings["min_width"]
        nav_rail.min_extended_width = rail_settings["min_extended_width"]
        header_support_text.visible = rail_settings["extended"]
        page.update()

    page.on_resize = sync_shell_layout
    state.on_connect(sync_workspace_metrics)
    state.on_history_update(sync_workspace_metrics)
    state.on_profiles_update(sync_workspace_metrics)

    # App layout
    page.add(
        ft.Column(
            [
                ft.Container(
                    content=ft.Row(
                        [
                            ft.Container(
                                content=ft.Icon(ft.Icons.TERMINAL, size=24, color=hpe.HPE_GREEN),
                                padding=ft.Padding.all(10),
                                border_radius=14,
                                bgcolor=ft.Colors.with_opacity(0.08, hpe.HPE_GREEN),
                            ),
                            ft.Column(
                                [
                                    ft.Text(
                                        APP_TITLE,
                                        size=22,
                                        weight=ft.FontWeight.W_700,
                                        color=hpe.WHITE,
                                    ),
                                    header_support_text,
                                ],
                                spacing=4,
                                tight=True,
                                expand=True,
                            ),
                            ft.Text(
                                "HPE", size=14, weight=ft.FontWeight.W_600, color=hpe.JADE_GREEN
                            ),
                        ],
                        spacing=12,
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    ),
                    padding=ft.Padding.symmetric(horizontal=20, vertical=16),
                    bgcolor=hpe.CHARCOAL,
                ),
                ft.Row(
                    [
                        nav_rail,
                        ft.VerticalDivider(width=1, color=ft.Colors.with_opacity(0.10, hpe.WHITE)),
                        view_container,
                    ],
                    expand=True,
                    spacing=0,
                ),
                status_bar,
            ],
            expand=True,
            spacing=0,
        )
    )

    sync_shell_layout()
    sync_workspace_metrics()

    logger.info("SAP Automation GUI started")
    audit_event("app_start", "success")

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
