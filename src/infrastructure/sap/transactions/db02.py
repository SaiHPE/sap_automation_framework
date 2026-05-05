"""
DB02 DBA Cockpit transaction handler.
Exports the Space > Databases result grid to a managed Excel file.
"""

from __future__ import annotations

import logging
import subprocess
import time
from collections import deque
from pathlib import Path

import pandas as pd

from src.export.excel import export_to_excel
from src.utils.constants import EXPORTS_EXCEL_DIR

logger = logging.getLogger(__name__)

TEXT_ATTRIBUTES = ("Text", "Name", "Tooltip", "DefaultTooltip", "Title")
EXPORT_MENU_TEXTS = (
    "Export to Microsoft Excel",
    "Microsoft Excel",
    "Spreadsheet",
    "Excel",
)


class DB02Transaction:
    """DB02 DBA Cockpit transaction handler."""

    @staticmethod
    def run(session) -> Path:
        """
        Navigate DB02 to Space > Databases and export the active result set.

        Args:
            session: win32com SAP session object

        Returns:
            Path to the exported Excel file
        """
        time.sleep(3)
        DB02Transaction._ensure_scriptable_mode(session)

        if not DB02Transaction._is_databases_view_active(session):
            DB02Transaction._navigate_to_databases_view(session)
            time.sleep(2)

        export_path = DB02Transaction._try_native_export(session)
        if export_path:
            return export_path

        logger.info("DB02 native export did not produce a managed file, trying manual extraction")
        return DB02Transaction._manual_extract(session)

    @staticmethod
    def _safe_getattr(obj, attr: str, default=None):
        try:
            return getattr(obj, attr)
        except Exception:
            return default

    @staticmethod
    def _safe_find_by_id(session, element_id: str):
        for method_name in ("FindById", "findById"):
            method = DB02Transaction._safe_getattr(session, method_name)
            if not callable(method):
                continue
            try:
                return method(element_id)
            except Exception:
                continue
        return None

    @staticmethod
    def _normalize_text(value: str) -> str:
        return " ".join((value or "").strip().split()).casefold()

    @staticmethod
    def _has_html_viewer(session) -> bool:
        for element in DB02Transaction._walk_elements(session, max_nodes=160):
            element_type = str(DB02Transaction._safe_getattr(element, "Type", "") or "")
            subtype = str(DB02Transaction._safe_getattr(element, "SubType", "") or "")
            if (
                element_type == "GuiShell"
                and DB02Transaction._normalize_text(subtype) == "htmlviewer"
            ):
                return True
        return False

    @staticmethod
    def _ensure_scriptable_mode(session):
        if not DB02Transaction._has_html_viewer(session):
            return

        raise RuntimeError(
            "DB02 is rendered inside an SAP HTMLViewer on this system. "
            "SAP GUI scripting cannot access the inner Space > Databases controls here."
        )

    @staticmethod
    def _iter_children(element):
        children = DB02Transaction._safe_getattr(element, "Children")
        if not children:
            return

        count = DB02Transaction._safe_getattr(children, "Count", 0) or 0
        for index in range(int(count)):
            child = None
            try:
                child = children(index)
            except Exception:
                try:
                    child = children.Item(index)
                except Exception:
                    child = None
            if child is not None:
                yield child

    @staticmethod
    def _walk_elements(root, max_nodes: int = 800):
        queue = deque(DB02Transaction._seed_roots(root))
        seen = set()
        visited = 0

        while queue and visited < max_nodes:
            element = queue.popleft()
            visited += 1

            element_id = DB02Transaction._safe_getattr(element, "Id", "")
            marker = element_id or f"{visited}:{DB02Transaction._safe_getattr(element, 'Type', '')}"
            if marker in seen:
                continue
            seen.add(marker)

            yield element

            for child in DB02Transaction._iter_children(element):
                queue.append(child)

    @staticmethod
    def _seed_roots(root) -> list:
        seeds = [root]

        finder = DB02Transaction._safe_getattr(root, "findById")
        if not callable(finder):
            finder = DB02Transaction._safe_getattr(root, "FindById")

        if not callable(finder):
            return seeds

        for element_id in ("wnd[0]", "wnd[0]/usr", "wnd[1]", "wnd[1]/usr"):
            try:
                element = finder(element_id)
            except Exception:
                element = None
            if element is not None:
                seeds.append(element)

        return seeds

    @staticmethod
    def _element_texts(element) -> list[str]:
        values = []
        for attr in TEXT_ATTRIBUTES:
            value = DB02Transaction._safe_getattr(element, attr, "")
            if isinstance(value, str):
                value = value.strip()
                if value:
                    values.append(value)
        return values

    @staticmethod
    def _matches_text(element, targets: tuple[str, ...]) -> bool:
        texts = [
            DB02Transaction._normalize_text(text)
            for text in DB02Transaction._element_texts(element)
        ]
        if not texts:
            return False

        for target in targets:
            normalized_target = DB02Transaction._normalize_text(target)
            if not normalized_target:
                continue
            for text in texts:
                if (
                    text == normalized_target
                    or normalized_target in text
                    or text in normalized_target
                ):
                    return True
        return False

    @staticmethod
    def _is_clickable(element) -> bool:
        for method_name in ("Press", "press", "Select", "select", "Click", "click"):
            if callable(DB02Transaction._safe_getattr(element, method_name)):
                return True
        return False

    @staticmethod
    def _activate_element(element) -> bool:
        for method_name in ("Press", "press", "Select", "select", "Click", "click"):
            method = DB02Transaction._safe_getattr(element, method_name)
            if callable(method):
                try:
                    method()
                    return True
                except Exception:
                    continue
        return False

    @staticmethod
    def _find_matching_elements(
        session,
        targets: tuple[str, ...],
        clickable_only: bool = False,
        preferred_window: str = "",
    ) -> list:
        candidates = []
        for element in DB02Transaction._walk_elements(session):
            element_id = str(DB02Transaction._safe_getattr(element, "Id", "") or "")
            if preferred_window and not element_id.startswith(preferred_window):
                continue
            if clickable_only and not DB02Transaction._is_clickable(element):
                continue
            if DB02Transaction._matches_text(element, targets):
                candidates.append(element)

        def _sort_key(element):
            element_id = str(DB02Transaction._safe_getattr(element, "Id", "") or "")
            text = " ".join(DB02Transaction._element_texts(element))
            return (
                0 if preferred_window and element_id.startswith(preferred_window) else 1,
                0
                if DB02Transaction._normalize_text(text)
                in {DB02Transaction._normalize_text(t) for t in targets}
                else 1,
                len(element_id),
            )

        return sorted(candidates, key=_sort_key)

    @staticmethod
    def _press_matching_element(
        session,
        targets: tuple[str, ...],
        preferred_window: str = "",
    ) -> bool:
        for element in DB02Transaction._find_matching_elements(
            session,
            targets,
            clickable_only=True,
            preferred_window=preferred_window,
        ):
            element_id = DB02Transaction._safe_getattr(element, "Id", "")
            try:
                if DB02Transaction._activate_element(element):
                    logger.info("DB02 pressed element %s for text %s", element_id, targets)
                    return True
            except Exception:
                logger.debug("Failed to activate DB02 element %s", element_id, exc_info=True)

        if preferred_window:
            for element in DB02Transaction._find_matching_elements(
                session,
                targets,
                clickable_only=True,
            ):
                element_id = DB02Transaction._safe_getattr(element, "Id", "")
                try:
                    if DB02Transaction._activate_element(element):
                        logger.info(
                            "DB02 pressed fallback element %s for text %s", element_id, targets
                        )
                        return True
                except Exception:
                    logger.debug(
                        "Failed to activate DB02 fallback element %s", element_id, exc_info=True
                    )

        return False

    @staticmethod
    def _collect_grid_candidates(session) -> list[tuple]:
        candidates = []
        for element in DB02Transaction._walk_elements(session):
            try:
                row_count = int(DB02Transaction._safe_getattr(element, "RowCount", -1))
            except Exception:
                row_count = -1

            try:
                column_order = DB02Transaction._safe_getattr(element, "ColumnOrder")
                column_count = len(list(column_order)) if column_order else 0
            except Exception:
                column_count = 0

            if column_count == 0:
                try:
                    column_count = int(
                        DB02Transaction._safe_getattr(element, "ColumnCount", 0) or 0
                    )
                except Exception:
                    column_count = 0

            if row_count < 0 or (
                column_count <= 0
                and not callable(DB02Transaction._safe_getattr(element, "GetCellValue"))
            ):
                continue

            candidates.append((element, row_count, column_count))

        return sorted(candidates, key=lambda item: (item[2], item[1]), reverse=True)

    @staticmethod
    def _find_best_grid(session):
        candidates = DB02Transaction._collect_grid_candidates(session)
        if not candidates:
            return None

        element, row_count, column_count = candidates[0]
        logger.info(
            "DB02 selected grid candidate %s (rows=%s, columns=%s)",
            DB02Transaction._safe_getattr(element, "Id", ""),
            row_count,
            column_count,
        )
        return element

    @staticmethod
    def _is_databases_view_active(session) -> bool:
        grid = DB02Transaction._find_best_grid(session)
        has_export_button = bool(
            DB02Transaction._find_matching_elements(
                session,
                ("Export",),
                clickable_only=True,
                preferred_window="wnd[0]",
            )
        )
        has_databases_text = bool(
            DB02Transaction._find_matching_elements(
                session,
                ("Databases",),
                clickable_only=False,
            )
        )
        return bool(grid and (has_export_button or has_databases_text))

    @staticmethod
    def _log_control_snapshot(session, label: str, max_entries: int = 120):
        lines = []
        for index, element in enumerate(
            DB02Transaction._walk_elements(session, max_nodes=max_entries), start=1
        ):
            element_id = DB02Transaction._safe_getattr(element, "Id", "")
            element_type = DB02Transaction._safe_getattr(element, "Type", "")
            texts = " | ".join(DB02Transaction._element_texts(element))
            try:
                row_count = DB02Transaction._safe_getattr(element, "RowCount", "")
            except Exception:
                row_count = ""
            try:
                column_count = DB02Transaction._safe_getattr(element, "ColumnCount", "")
            except Exception:
                column_count = ""
            lines.append(
                f"{index:03d} type={element_type!s:<18} "
                f"rows={row_count!s:<4} cols={column_count!s:<4} "
                f"id={element_id} text={texts}"
            )

        logger.info("DB02 control snapshot (%s):\n%s", label, "\n".join(lines))

    @staticmethod
    def _navigate_to_databases_view(session):
        DB02Transaction._ensure_scriptable_mode(session)

        if DB02Transaction._is_databases_view_active(session):
            return

        logger.info("Navigating DB02 to Space > Databases")

        if DB02Transaction._press_matching_element(
            session, ("Databases",), preferred_window="wnd[0]"
        ):
            time.sleep(1.5)
            if DB02Transaction._is_databases_view_active(session):
                return

        if DB02Transaction._press_matching_element(session, ("Space",), preferred_window="wnd[0]"):
            time.sleep(0.8)

            if DB02Transaction._press_matching_element(
                session, ("Databases",), preferred_window="wnd[1]"
            ):
                time.sleep(1.5)
                if DB02Transaction._is_databases_view_active(session):
                    return

            if DB02Transaction._press_matching_element(session, ("Databases",)):
                time.sleep(1.5)
                if DB02Transaction._is_databases_view_active(session):
                    return

        DB02Transaction._log_control_snapshot(session, "navigate_to_databases_failed")
        if DB02Transaction._has_html_viewer(session):
            raise RuntimeError(
                "DB02 is rendered inside an SAP HTMLViewer on this system, "
                "so SAP GUI scripting cannot see the inner navigation controls."
            )
        raise RuntimeError("Could not navigate DB02 to the Space > Databases view")

    @staticmethod
    def _press_toolbar_button(session, button_id: str) -> bool:
        try:
            session.FindById(button_id).Press()
            return True
        except Exception:
            return False

    @staticmethod
    def _fill_save_dialog(session, export_file: Path) -> bool:
        for window_id in ("wnd[1]", "wnd[2]"):
            try:
                path_field = session.FindById(f"{window_id}/usr/ctxtDY_PATH")
                file_field = session.FindById(f"{window_id}/usr/ctxtDY_FILENAME")
            except Exception:
                continue

            path_field.Text = str(export_file.parent.absolute())
            file_field.Text = export_file.name

            saved = False
            for button_id in (
                f"{window_id}/tbar[0]/btn[11]",
                f"{window_id}/tbar[0]/btn[0]",
            ):
                if DB02Transaction._press_toolbar_button(session, button_id):
                    saved = True
                    break

            if not saved:
                return False

            time.sleep(2)

            for confirm_id in ("wnd[1]/tbar[0]/btn[0]", "wnd[2]/tbar[0]/btn[0]"):
                DB02Transaction._press_toolbar_button(session, confirm_id)

            return export_file.exists()

        return False

    @staticmethod
    def _find_recent_export(output_dir: Path, prefix: str, started_at: float) -> Path | None:
        matches = sorted(
            output_dir.glob(f"{prefix}_*.xlsx"),
            key=lambda path: path.stat().st_mtime,
            reverse=True,
        )
        for path in matches:
            try:
                if path.stat().st_mtime >= started_at - 1:
                    return path
            except OSError:
                continue
        return None

    @staticmethod
    def _try_dropdown_export(session, export_file: Path, started_at: float) -> Path | None:
        if not DB02Transaction._press_matching_element(
            session, ("Export",), preferred_window="wnd[0]"
        ):
            return None

        time.sleep(0.8)

        DB02Transaction._press_matching_element(
            session,
            EXPORT_MENU_TEXTS,
            preferred_window="wnd[1]",
        ) or DB02Transaction._press_matching_element(session, EXPORT_MENU_TEXTS)

        time.sleep(1.0)

        if DB02Transaction._fill_save_dialog(session, export_file):
            return export_file

        if export_file.exists():
            return export_file

        return DB02Transaction._find_recent_export(export_file.parent, "DB02", started_at)

    @staticmethod
    def _try_grid_export(session, grid, export_file: Path, started_at: float) -> Path | None:
        try:
            if hasattr(grid, "SelectAll"):
                grid.SelectAll()
                time.sleep(0.3)
        except Exception:
            logger.debug("DB02 grid SelectAll failed", exc_info=True)

        try:
            if hasattr(grid, "pressToolbarContextButton"):
                grid.pressToolbarContextButton("&MB_EXPORT")
                time.sleep(0.4)
                if hasattr(grid, "selectContextMenuItem"):
                    for menu_item in ("&XXL", "&PC", "&EXCEL"):
                        try:
                            grid.selectContextMenuItem(menu_item)
                            time.sleep(0.8)
                            break
                        except Exception:
                            continue
        except Exception:
            logger.debug("DB02 toolbar export path failed", exc_info=True)

        if DB02Transaction._fill_save_dialog(session, export_file):
            return export_file

        try:
            if hasattr(grid, "ContextMenu") and hasattr(grid, "SelectContextMenuItem"):
                grid.ContextMenu()
                time.sleep(0.3)
                grid.SelectContextMenuItem("&XXL")
                time.sleep(0.8)
        except Exception:
            logger.debug("DB02 context-menu export path failed", exc_info=True)

        if DB02Transaction._fill_save_dialog(session, export_file):
            return export_file

        if export_file.exists():
            return export_file

        return DB02Transaction._find_recent_export(export_file.parent, "DB02", started_at)

    @staticmethod
    def _try_native_export(session) -> Path | None:
        output_dir = EXPORTS_EXCEL_DIR
        output_dir.mkdir(parents=True, exist_ok=True)

        timestamp = time.strftime("%Y%m%d_%H%M%S")
        export_file = output_dir / f"DB02_{timestamp}.xlsx"
        started_at = time.time()

        try:
            export_path = DB02Transaction._try_dropdown_export(session, export_file, started_at)
            if export_path:
                logger.info("DB02 exported via toolbar dropdown: %s", export_path)
                return export_path

            grid = DB02Transaction._find_best_grid(session)
            if grid:
                export_path = DB02Transaction._try_grid_export(
                    session, grid, export_file, started_at
                )
                if export_path:
                    logger.info("DB02 exported via grid interaction: %s", export_path)
                    return export_path
        except Exception as ex:
            logger.warning("DB02 native export failed: %s", ex)

        return None

    @staticmethod
    def _manual_extract(session) -> Path:
        grid = DB02Transaction._find_best_grid(session)
        if not grid:
            DB02Transaction._log_control_snapshot(session, "manual_extract_no_grid")
            if DB02Transaction._has_html_viewer(session):
                raise RuntimeError(
                    "Could not find the DB02 Databases result grid because the page is "
                    "rendered in an SAP HTMLViewer container."
                )
            raise RuntimeError("Could not find the DB02 Databases result grid")

        data = DB02Transaction._extract_grid_data(grid)
        if not data:
            data = DB02Transaction._clipboard_extract(grid)

        if not data:
            DB02Transaction._log_control_snapshot(session, "manual_extract_no_data")
            raise RuntimeError("Could not extract DB02 Databases data from the SAP result view")

        df = pd.DataFrame(data)
        logger.info("Extracted %s rows from DB02", len(df))
        return export_to_excel(df, EXPORTS_EXCEL_DIR, prefix="DB02")

    @staticmethod
    def _extract_grid_data(grid) -> list[dict]:
        try:
            row_count = int(DB02Transaction._safe_getattr(grid, "RowCount", 0) or 0)
        except Exception:
            return []

        try:
            column_order = DB02Transaction._safe_getattr(grid, "ColumnOrder")
            columns = list(column_order) if column_order else []
        except Exception:
            columns = []

        if not columns:
            try:
                column_count = int(DB02Transaction._safe_getattr(grid, "ColumnCount", 0) or 0)
                columns = [
                    grid.GetColumnKey(index) if hasattr(grid, "GetColumnKey") else f"Col{index}"
                    for index in range(column_count)
                ]
            except Exception:
                columns = []

        if not columns:
            return []

        data = []
        for row in range(min(row_count, 500)):
            row_data = {}
            for column in columns:
                try:
                    value = grid.GetCellValue(row, column)
                    row_data[column] = value if value is not None else ""
                except Exception:
                    row_data[column] = ""

            if any(str(value).strip() for value in row_data.values()):
                data.append(row_data)

        return data

    @staticmethod
    def _clipboard_extract(grid) -> list[dict]:
        try:
            if hasattr(grid, "SelectAll"):
                grid.SelectAll()
                time.sleep(0.3)

            if hasattr(grid, "ContextMenu") and hasattr(grid, "SelectContextMenuItem"):
                grid.ContextMenu()
                time.sleep(0.2)
                grid.SelectContextMenuItem("&COPY")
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

            headers = [value.strip() for value in lines[0].split("\t")]
            data = []
            for line in lines[1:]:
                values = [value.strip() for value in line.split("\t")]
                if len(values) == len(headers):
                    data.append(dict(zip(headers, values, strict=False)))

            logger.info("DB02 clipboard extraction got %s rows", len(data))
            return data

        except Exception as ex:
            logger.warning("DB02 clipboard extraction failed: %s", ex)
            return []
