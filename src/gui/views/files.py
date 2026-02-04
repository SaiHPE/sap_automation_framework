"""
Files view - Browse exported files section.
"""
import flet as ft
from pathlib import Path
import os
import subprocess
import logging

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
            "excel": Path("reports/excel"),
            "screenshots": Path("reports/screenshots"),
            "pdf": Path("reports/pdf"),
        }
        
        folder = folder_map.get(self.current_folder, Path("reports/excel"))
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
                ft.Text(file_path.name, size=11, expand=True),
                ft.Text(size_str, size=10, color=ft.Colors.GREY_400),
            ], spacing=8),
            padding=ft.Padding(8, 4, 8, 4),
            border_radius=5,
            on_click=lambda e, p=file_path: self._open_file(p),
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
            "excel": Path("reports/excel"),
            "screenshots": Path("reports/screenshots"),
            "pdf": Path("reports/pdf"),
        }
        
        folder = folder_map.get(self.current_folder, Path("reports"))
        folder.mkdir(parents=True, exist_ok=True)
        
        try:
            subprocess.Popen(['explorer', str(folder.absolute())])
        except Exception as ex:
            logger.error(f"Failed to open folder: {ex}")
