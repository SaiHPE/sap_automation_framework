"""
Files view - Browse exported files section.
"""
import flet as ft
from pathlib import Path
import os
import subprocess
import logging

from src.services.history_service import clear_artifact_references
from src.utils.audit import audit_event
from src.utils.constants import EXPORTS_EXCEL_DIR, EXPORTS_PDF_DIR, EXPORTS_SCREENSHOTS_DIR

logger = logging.getLogger(__name__)


class FilesView(ft.Container):
    """Files browser section."""
    
    def __init__(self, app_page: ft.Page, state):
        super().__init__()
        self._page = app_page
        self.state = state
        self._build()
    
    def _build(self):
        """Build the files view UI."""
        
        # Tab buttons - Flet 0.80+ uses content= for TextButton
        self.excel_tab = ft.TextButton(
            content=ft.Row([
                ft.Icon(ft.Icons.TABLE_CHART, size=16),
                ft.Text("Excel"),
            ], spacing=5, tight=True),
            on_click=lambda e: self._show_tab("excel")
        )
        self.screenshot_tab = ft.TextButton(
            content=ft.Row([
                ft.Icon(ft.Icons.PHOTO, size=16),
                ft.Text("Screenshots"),
            ], spacing=5, tight=True),
            on_click=lambda e: self._show_tab("screenshots")
        )
        self.pdf_tab = ft.TextButton(
            content=ft.Row([
                ft.Icon(ft.Icons.PICTURE_AS_PDF, size=16),
                ft.Text("PDF"),
            ], spacing=5, tight=True),
            on_click=lambda e: self._show_tab("pdf")
        )
        
        # Refresh button
        self.refresh_btn = ft.IconButton(
            icon=ft.Icons.REFRESH,
            icon_size=20,
            tooltip="Refresh files",
            on_click=lambda e: self._refresh_files()
        )
        
        # Open folder button
        self.open_folder_btn = ft.IconButton(
            icon=ft.Icons.FOLDER_OPEN,
            icon_size=20,
            tooltip="Open folder",
            on_click=self._open_current_folder
        )
        
        # File list
        self.file_list = ft.ListView(
            expand=True,
            spacing=2,
            height=200,
        )
        
        self.current_folder = "excel"
        
        # Layout
        self.content = ft.Column([
            ft.Row([
                ft.Text("Exported Files", size=14, weight=ft.FontWeight.W_500),
                self.refresh_btn,
                self.open_folder_btn,
            ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
            ft.Row([
                self.excel_tab,
                self.screenshot_tab,
                self.pdf_tab,
            ], spacing=5),
            self.file_list,
        ], spacing=10)
        
        self.padding = 15
        self.bgcolor = ft.Colors.with_opacity(0.05, ft.Colors.WHITE)
        self.border_radius = 10
        self.expand = True
        
        # Initial load
        self._refresh_files()
    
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
        
        # Get files sorted by modification time (newest first)
        files = sorted(
            folder.glob("*.*"),
            key=lambda f: f.stat().st_mtime,
            reverse=True
        )[:20]  # Limit to 20 most recent
        
        self.file_list.controls.clear()
        
        if not files:
            self.file_list.controls.append(
                ft.Text("No files found", size=12, color=ft.Colors.GREY_400)
            )
        else:
            for file_path in files:
                self.file_list.controls.append(
                    self._create_file_row(file_path)
                )
        
        self._page.update()
    
    def _create_file_row(self, file_path: Path) -> ft.Control:
        """Create a file row with icon and name."""
        # Determine icon
        ext = file_path.suffix.lower()
        if ext == '.xlsx':
            icon = ft.Icons.TABLE_CHART
            color = ft.Colors.GREEN_400
        elif ext == '.pdf':
            icon = ft.Icons.PICTURE_AS_PDF
            color = ft.Colors.RED_400
        elif ext in ['.png', '.jpg', '.jpeg']:
            icon = ft.Icons.IMAGE
            color = ft.Colors.BLUE_400
        else:
            icon = ft.Icons.INSERT_DRIVE_FILE
            color = ft.Colors.GREY_400
        
        # File size
        size_bytes = file_path.stat().st_size
        if size_bytes < 1024:
            size_str = f"{size_bytes} B"
        elif size_bytes < 1024 * 1024:
            size_str = f"{size_bytes / 1024:.1f} KB"
        else:
            size_str = f"{size_bytes / (1024 * 1024):.1f} MB"
        
        return ft.Container(
            content=ft.Row([
                ft.Icon(icon, color=color, size=18),
                ft.Container(
                    content=ft.Column(
                        [
                            ft.Text(file_path.name, size=11),
                            ft.Text(size_str, size=10, color=ft.Colors.GREY_400),
                        ],
                        spacing=2,
                    ),
                    expand=True,
                    on_click=lambda e, p=file_path: self._open_file(p),
                ),
                ft.IconButton(
                    icon=ft.Icons.DELETE_OUTLINE,
                    icon_size=16,
                    tooltip="Delete file",
                    on_click=lambda e, p=file_path: self._confirm_delete_file(p),
                ),
            ], spacing=8, vertical_alignment=ft.CrossAxisAlignment.CENTER),
            padding=ft.Padding(8, 4, 8, 4),
            border_radius=5,
            on_hover=lambda e: self._on_hover(e),
        )
    
    def _on_hover(self, e):
        """Handle hover effect."""
        e.control.bgcolor = ft.Colors.WHITE10 if e.data == "true" else None
        e.control.update()
    
    def _open_file(self, file_path: Path):
        """Open file with default application."""
        try:
            os.startfile(file_path)
        except Exception as ex:
            logger.error(f"Failed to open file: {ex}")
            self.state.set_status(f"Cannot open file", ft.Colors.RED_400)
    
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
            subprocess.Popen(['explorer', str(folder.absolute())])
        except Exception as ex:
            logger.error(f"Failed to open folder: {ex}")

    def _confirm_delete_file(self, file_path: Path):
        """Confirm and delete a managed export file."""
        def on_confirm(e):
            dialog.open = False
            try:
                if file_path.exists():
                    file_path.unlink()
                clear_artifact_references(file_path)
                audit_event("artifact_delete", self.current_folder, "success", file_path=str(file_path))
                self.state.set_status(f"Deleted {file_path.name}", ft.Colors.GREEN_400)
                self._refresh_files()
            except Exception as ex:
                logger.error(f"Failed to delete file: {ex}")
                audit_event("artifact_delete", self.current_folder, "failure", file_path=str(file_path))
                self.state.set_status("Cannot delete file", ft.Colors.RED_400)
            self._page.update()

        def on_cancel(e):
            dialog.open = False
            self._page.update()

        dialog = ft.AlertDialog(
            title=ft.Text("Delete File"),
            content=ft.Text(f"Delete '{file_path.name}' from managed storage?"),
            actions=[
                ft.TextButton("Cancel", on_click=on_cancel),
                ft.TextButton("Delete", on_click=on_confirm),
            ],
        )
        self._page.overlay.append(dialog)
        dialog.open = True
        self._page.update()
