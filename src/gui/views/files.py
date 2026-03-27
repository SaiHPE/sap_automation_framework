"""
Files view - Browse exported files section.
"""

from datetime import datetime
import logging
import os
from pathlib import Path
import subprocess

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
from src.services.history_service import clear_artifact_references
from src.utils.audit import audit_event
from src.utils.constants import EXPORTS_EXCEL_DIR, EXPORTS_PDF_DIR, EXPORTS_SCREENSHOTS_DIR

logger = logging.getLogger(__name__)

_MANAGED_FILE_EXTENSIONS = {
    "excel": {".xlsx", ".xlsm", ".xls"},
    "screenshots": {".png", ".jpg", ".jpeg"},
    "pdf": {".pdf"},
}


def _is_lock_artifact(file_path: Path) -> bool:
    """Return True for temporary lock files created by Office/LibreOffice."""
    name = file_path.name.lower()
    return (
        name.startswith("~$")
        or name.startswith(".~lock.")
        or name.endswith(".tmp")
        or name.endswith(".bak")
        or name.endswith("#")
    )


def list_managed_files(folder: Path, category: str, limit: int = 20) -> list[Path]:
    """Return recent managed files for a category, excluding temp artifacts."""
    allowed_extensions = _MANAGED_FILE_EXTENSIONS.get(category, set())
    files = [
        file_path
        for file_path in folder.iterdir()
        if file_path.is_file()
        and file_path.suffix.lower() in allowed_extensions
        and not _is_lock_artifact(file_path)
    ]
    return sorted(files, key=lambda path: path.stat().st_mtime, reverse=True)[:limit]


class FilesView(ft.Container):
    """Files browser section."""

    def __init__(self, app_page: ft.Page, state):
        super().__init__()
        self._page = app_page
        self.state = state
        self.current_folder = "excel"
        self._build()

    def _build(self):
        """Build the files view UI."""
        self.excel_tab = ft.TextButton(
            content=ft.Row(
                [ft.Icon(ft.Icons.TABLE_CHART, size=16), ft.Text("Excel")],
                spacing=6,
                tight=True,
            ),
            on_click=lambda e: self._show_tab("excel"),
        )
        self.screenshot_tab = ft.TextButton(
            content=ft.Row(
                [ft.Icon(ft.Icons.PHOTO, size=16), ft.Text("Screenshots")],
                spacing=6,
                tight=True,
            ),
            on_click=lambda e: self._show_tab("screenshots"),
        )
        self.pdf_tab = ft.TextButton(
            content=ft.Row(
                [ft.Icon(ft.Icons.PICTURE_AS_PDF, size=16), ft.Text("PDF")],
                spacing=6,
                tight=True,
            ),
            on_click=lambda e: self._show_tab("pdf"),
        )

        self.refresh_btn = ft.IconButton(
            icon=ft.Icons.REFRESH,
            icon_size=20,
            tooltip="Refresh files",
            on_click=lambda e: self._refresh_files(),
        )

        self.open_folder_btn = ft.IconButton(
            icon=ft.Icons.FOLDER_OPEN,
            icon_size=20,
            tooltip="Open folder",
            on_click=self._open_current_folder,
        )

        self.folder_hint = ft.Text(
            "",
            size=12,
            color=hpe.TEXT_SECONDARY,
            selectable=True,
            max_lines=2,
            overflow=ft.TextOverflow.ELLIPSIS,
        )
        self.collection_summary = ft.Text(
            "",
            size=11,
            color=hpe.TEXT_MUTED,
        )
        self.inline_status = InlineStatus("", "neutral")
        self.file_list = ft.ListView(expand=True, spacing=8, padding=0)

        self.content = ft.Column(
            [
                build_section_header(
                    "Exported Files",
                    "Browse and manage the generated Excel, screenshot, and PDF outputs stored on this workstation.",
                    actions=[self.refresh_btn, self.open_folder_btn],
                ),
                ft.Row(
                    [self.excel_tab, self.screenshot_tab, self.pdf_tab],
                    spacing=8,
                    wrap=True,
                ),
                self.folder_hint,
                self.collection_summary,
                self.inline_status,
                self.file_list,
            ],
            spacing=12,
            expand=True,
            tight=True,
        )

        apply_panel_style(self, padding=18)

        self._refresh_files()

    def _set_local_status(self, message: str, tone: str):
        """Update inline and footer status."""
        palette = {
            "neutral": hpe.TEXT_SECONDARY,
            "info": hpe.CYAN,
            "success": hpe.HPE_GREEN,
            "warning": hpe.WARNING,
            "error": hpe.ERROR,
        }
        self.inline_status.set_state(message, tone)
        self.state.set_status(message, palette.get(tone, hpe.TEXT_SECONDARY))

    def _show_tab(self, tab: str):
        """Switch to a file tab."""
        self.current_folder = tab
        self._refresh_files()

    def _refresh_files(self):
        """Refresh file list for current folder."""
        folder_map = {
            "excel": EXPORTS_EXCEL_DIR,
            "screenshots": EXPORTS_SCREENSHOTS_DIR,
            "pdf": EXPORTS_PDF_DIR,
        }

        folder = folder_map.get(self.current_folder, EXPORTS_EXCEL_DIR)
        folder.mkdir(parents=True, exist_ok=True)
        self.folder_hint.value = f"Folder: {folder}"

        files = list_managed_files(folder, self.current_folder, limit=20)
        folder_name = {
            "excel": "Excel exports",
            "screenshots": "screenshots",
            "pdf": "PDF reports",
        }.get(self.current_folder, "files")
        self.collection_summary.value = (
            f"Showing {len(files)} recent {folder_name} from managed storage."
            if files
            else f"No {folder_name} in managed storage yet."
        )

        self.file_list.controls.clear()
        if not files:
            self.file_list.controls.append(
                build_empty_state(
                    ft.Icons.FOLDER_COPY_OUTLINED,
                    "No files found",
                    "Generated outputs for this category will appear here after a run completes.",
                )
            )
        else:
            for file_path in files:
                self.file_list.controls.append(self._create_file_row(file_path))

        self._highlight_active_tab()
        self._page.update()

    def _highlight_active_tab(self):
        """Apply lightweight active state to the tab buttons."""
        buttons = {
            "excel": self.excel_tab,
            "screenshots": self.screenshot_tab,
            "pdf": self.pdf_tab,
        }
        for name, button in buttons.items():
            active = name == self.current_folder
            button.style = ft.ButtonStyle(
                bgcolor=ft.Colors.with_opacity(0.16, hpe.HPE_GREEN) if active else None,
                color=hpe.WHITE if active else hpe.TEXT_SECONDARY,
                shape=ft.RoundedRectangleBorder(radius=10),
            )

    def _create_file_row(self, file_path: Path) -> ft.Control:
        """Create a richer file row with metadata and actions."""
        ext = file_path.suffix.lower()
        if ext == ".xlsx":
            icon = ft.Icons.TABLE_CHART
            color = hpe.HPE_GREEN
            kind = "Excel"
        elif ext == ".pdf":
            icon = ft.Icons.PICTURE_AS_PDF
            color = hpe.ERROR
            kind = "PDF"
        elif ext in [".png", ".jpg", ".jpeg"]:
            icon = ft.Icons.IMAGE
            color = hpe.CYAN
            kind = "Screenshot"
        else:
            icon = ft.Icons.INSERT_DRIVE_FILE
            color = hpe.TEXT_SECONDARY
            kind = "File"

        size_bytes = file_path.stat().st_size
        if size_bytes < 1024:
            size_str = f"{size_bytes} B"
        elif size_bytes < 1024 * 1024:
            size_str = f"{size_bytes / 1024:.1f} KB"
        else:
            size_str = f"{size_bytes / (1024 * 1024):.1f} MB"

        modified_text = file_path.stat().st_mtime
        modified = datetime.fromtimestamp(modified_text).strftime("%Y-%m-%d %H:%M")

        metadata = ft.Row(
            [
                build_meta_chip(kind, color=color, icon=icon),
                build_meta_chip(size_str, color=hpe.TEXT_SECONDARY, icon=ft.Icons.STORAGE),
                build_meta_chip(modified, color=hpe.TEXT_SECONDARY, icon=ft.Icons.SCHEDULE),
            ],
            spacing=8,
            wrap=True,
            run_spacing=8,
        )

        actions = ft.Row(
            [
                ft.TextButton(
                    "Open",
                    icon=ft.Icons.OPEN_IN_NEW,
                    on_click=lambda e, p=file_path: self._open_file(p),
                ),
                ft.TextButton(
                    "Delete",
                    icon=ft.Icons.DELETE_OUTLINE,
                    on_click=lambda e, p=file_path: self._confirm_delete_file(p),
                ),
            ],
            spacing=6,
            wrap=True,
            alignment=ft.MainAxisAlignment.END,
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
                                        ft.Text(
                                            file_path.name,
                                            size=12,
                                            weight=ft.FontWeight.W_600,
                                            max_lines=1,
                                            overflow=ft.TextOverflow.ELLIPSIS,
                                            tooltip=file_path.name,
                                        ),
                                        metadata,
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
                            ft.ResponsiveRowBreakpoint.LG: 8,
                            ft.ResponsiveRowBreakpoint.XL: 9,
                        },
                    ),
                    ft.Container(
                        content=actions,
                        alignment=ft.Alignment.CENTER_RIGHT,
                        col={
                            ft.ResponsiveRowBreakpoint.XS: 12,
                            ft.ResponsiveRowBreakpoint.MD: 12,
                            ft.ResponsiveRowBreakpoint.LG: 4,
                            ft.ResponsiveRowBreakpoint.XL: 3,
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

    def _open_file(self, file_path: Path):
        """Open file with default application."""
        try:
            os.startfile(file_path)
            self._set_local_status(f"Opened {file_path.name}", "info")
        except Exception as ex:
            logger.error(f"Failed to open file: {ex}")
            self._set_local_status("Cannot open file", "error")

    def _open_current_folder(self, e):
        """Open current folder in explorer."""
        folder_map = {
            "excel": EXPORTS_EXCEL_DIR,
            "screenshots": EXPORTS_SCREENSHOTS_DIR,
            "pdf": EXPORTS_PDF_DIR,
        }

        folder = folder_map.get(self.current_folder, EXPORTS_EXCEL_DIR.parent)
        folder.mkdir(parents=True, exist_ok=True)

        try:
            subprocess.Popen(["explorer", str(folder.absolute())])
            self._set_local_status(f"Opened folder {folder.name}", "info")
        except Exception as ex:
            logger.error(f"Failed to open folder: {ex}")
            self._set_local_status("Cannot open folder", "error")

    def _confirm_delete_file(self, file_path: Path):
        """Confirm and delete a managed export file."""

        def handle_delete():
            try:
                if file_path.exists():
                    file_path.unlink()
                clear_artifact_references(file_path)
                audit_event(
                    "artifact_delete",
                    "success",
                    artifact_type=self.current_folder,
                    file_path=str(file_path),
                )
                self._set_local_status(f"Deleted {file_path.name}", "success")
                self._refresh_files()
            except Exception as ex:
                logger.error(f"Failed to delete file: {ex}")
                audit_event(
                    "artifact_delete",
                    "failure",
                    artifact_type=self.current_folder,
                    file_path=str(file_path),
                    details={"error": str(ex)[:240]},
                )
                self._set_local_status("Cannot delete file", "error")
            self._page.update()

        show_confirm_dialog(
            self._page,
            "Delete File",
            f"Delete '{file_path.name}' from managed storage?",
            handle_delete,
            confirm_text="Delete file",
        )
