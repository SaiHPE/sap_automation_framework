"""
ST06 Operating System Monitor transaction handler.
Exports the active ST06 result list to a managed Excel file.
"""

import logging
import subprocess
import time
from pathlib import Path

import pandas as pd

from src.export.excel import export_to_excel
from src.utils.constants import EXPORTS_EXCEL_DIR

logger = logging.getLogger(__name__)


# ST06 typically uses a split-shell layout:
# navigation tree on the left and result list on the right.
RESULT_SHELL_PATHS = [
    "wnd[0]/shellcont/shellcont/shell/shellcont[1]/shell",
    "wnd[0]/shellcont[1]/shell",
]


class ST06Transaction:
    """ST06 Operating System Monitor transaction handler."""

    @staticmethod
    def run(session) -> Path:
        """
        Export the current ST06 result list to Excel.

        Args:
            session: win32com SAP session object

        Returns:
            Path to exported Excel file in the managed Excel folder
        """
        time.sleep(2)

        export_path = ST06Transaction._try_native_export(session)
        if export_path:
            return export_path

        logger.info(
            "ST06 native export did not produce a managed file, trying manual extraction..."
        )
        return ST06Transaction._manual_extract(session)

    @staticmethod
    def _find_result_shell(session):
        """Locate the ST06 result shell used for export/copy operations."""
        for path in RESULT_SHELL_PATHS:
            try:
                shell = session.FindById(path)
                if shell:
                    logger.info("Found ST06 result shell at: %s", path)
                    return shell
            except Exception:
                continue
        return None

    @staticmethod
    def _press_button_if_present(session, button_id: str) -> bool:
        """Press a popup toolbar button if it exists."""
        try:
            session.FindById(button_id).Press()
            logger.info("Pressed ST06 export button: %s", button_id)
            return True
        except Exception:
            return False

    @staticmethod
    def _fill_save_dialog(session, export_file: Path) -> bool:
        """Populate the SAP save dialog when SAP exposes path and filename fields."""
        try:
            path_field = session.FindById("wnd[1]/usr/ctxtDY_PATH")
            file_field = session.FindById("wnd[1]/usr/ctxtDY_FILENAME")
        except Exception:
            return False

        path_field.Text = str(export_file.parent.absolute())
        file_field.Text = export_file.name

        if not ST06Transaction._press_button_if_present(session, "wnd[1]/tbar[0]/btn[11]"):
            ST06Transaction._press_button_if_present(session, "wnd[1]/tbar[0]/btn[0]")

        time.sleep(2)
        return export_file.exists()

    @staticmethod
    def _find_recent_export(output_dir: Path, prefix: str, started_at: float) -> Path | None:
        """Find a recently created export file when SAP saves without an explicit path dialog."""
        matches = sorted(
            output_dir.glob(f"{prefix}_*.xlsx"), key=lambda path: path.stat().st_mtime, reverse=True
        )
        for path in matches:
            try:
                if path.stat().st_mtime >= started_at - 1:
                    return path
            except OSError:
                continue
        return None

    @staticmethod
    def _try_native_export(session) -> Path | None:
        """Use the recorded ST06 XXL export flow where available."""
        shell = ST06Transaction._find_result_shell(session)
        if not shell:
            logger.warning("Could not find ST06 result shell for export")
            return None

        output_dir = EXPORTS_EXCEL_DIR
        output_dir.mkdir(parents=True, exist_ok=True)
        timestamp = time.strftime("%Y%m%d_%H%M%S")
        export_file = output_dir / f"ST06_{timestamp}.xlsx"
        started_at = time.time()

        try:
            shell.pressToolbarContextButton("&MB_EXPORT")
            time.sleep(0.4)
            shell.selectContextMenuItem("&XXL")
            time.sleep(0.8)

            # Recorded flow: choose spreadsheet option, then confirm the export dialog.
            ST06Transaction._press_button_if_present(session, "wnd[1]/tbar[0]/btn[20]")
            time.sleep(0.6)

            if ST06Transaction._fill_save_dialog(session, export_file):
                logger.info("ST06 export saved via SAP save dialog: %s", export_file)
                return export_file

            ST06Transaction._press_button_if_present(session, "wnd[1]/tbar[0]/btn[0]")
            time.sleep(1.0)

            if ST06Transaction._fill_save_dialog(session, export_file):
                logger.info("ST06 export saved after confirmation dialog: %s", export_file)
                return export_file

            if export_file.exists():
                return export_file

            recent_export = ST06Transaction._find_recent_export(output_dir, "ST06", started_at)
            if recent_export:
                logger.info("Detected recent ST06 export file: %s", recent_export)
                return recent_export

        except Exception as ex:
            logger.warning("ST06 native export failed: %s", ex)

        return None

    @staticmethod
    def _manual_extract(session) -> Path:
        """Fallback to manual extraction from the ST06 result shell."""
        shell = ST06Transaction._find_result_shell(session)
        if not shell:
            raise RuntimeError("Could not find the ST06 result shell")

        data = ST06Transaction._extract_grid_data(shell)
        if not data:
            data = ST06Transaction._clipboard_extract(shell)

        if not data:
            raise RuntimeError("Could not extract ST06 data from the SAP result view")

        df = pd.DataFrame(data)
        logger.info("Extracted %s rows from ST06", len(df))
        return export_to_excel(df, EXPORTS_EXCEL_DIR, prefix="ST06")

    @staticmethod
    def _extract_grid_data(shell) -> list[dict]:
        """Extract tabular data from an ALV-like shell when row and column APIs are available."""
        try:
            row_count = shell.RowCount
        except Exception:
            return []

        try:
            column_order = shell.ColumnOrder
            columns = list(column_order) if column_order else []
        except Exception:
            columns = []

        if not columns:
            try:
                col_count = shell.ColumnCount
                columns = [
                    shell.GetColumnKey(i) if hasattr(shell, "GetColumnKey") else f"Col{i}"
                    for i in range(col_count)
                ]
            except Exception:
                columns = []

        if not columns:
            return []

        data = []
        for row in range(min(row_count, 500)):
            row_data = {}
            for col_name in columns:
                try:
                    value = shell.GetCellValue(row, col_name)
                    row_data[col_name] = value if value is not None else ""
                except Exception:
                    row_data[col_name] = ""

            if any(str(value).strip() for value in row_data.values()):
                data.append(row_data)

        return data

    @staticmethod
    def _clipboard_extract(shell) -> list[dict]:
        """Extract data by copying the shell contents to the clipboard."""
        try:
            if hasattr(shell, "SelectAll"):
                shell.SelectAll()
                time.sleep(0.3)

            if hasattr(shell, "ContextMenu"):
                shell.ContextMenu()
                time.sleep(0.2)
                shell.SelectContextMenuItem("&COPY")
                time.sleep(0.5)

            result = subprocess.run(
                ["powershell", "-command", "Get-Clipboard"],
                capture_output=True,
                text=True,
            )
            clipboard_text = result.stdout.strip()
            if not clipboard_text:
                return []

            lines = [line for line in clipboard_text.splitlines() if line.strip()]
            if len(lines) < 2:
                return []

            headers = [header.strip() for header in lines[0].split("\t")]
            data = []
            for line in lines[1:]:
                values = [value.strip() for value in line.split("\t")]
                if len(values) == len(headers):
                    data.append(dict(zip(headers, values, strict=False)))

            logger.info("ST06 clipboard extraction got %s rows", len(data))
            return data

        except Exception as ex:
            logger.warning("ST06 clipboard extraction failed: %s", ex)
            return []
