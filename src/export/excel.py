"""
Excel export utilities.
"""

import logging
from datetime import datetime
from pathlib import Path
from typing import Optional, Union

import pandas as pd
from openpyxl import load_workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

from src.utils import brand_palette as brand
from src.utils.audit import audit_event
from src.utils.constants import EXPORTS_EXCEL_DIR

logger = logging.getLogger(__name__)


def _excel_hex(hex_value: str) -> str:
    return hex_value.replace("#", "")


def _style_workbook(path: Path, sheet_name: str) -> None:
    workbook = load_workbook(path)
    sheet = workbook[sheet_name]

    header_fill = PatternFill("solid", fgColor=_excel_hex(brand.HPE_GREEN))
    alt_fill = PatternFill("solid", fgColor=_excel_hex(brand.LIGHT_CLOUD))
    border_side = Side(style="thin", color=_excel_hex(brand.DARK_CLOUD))
    cell_border = Border(
        left=border_side,
        right=border_side,
        top=border_side,
        bottom=border_side,
    )
    header_font = Font(color=_excel_hex(brand.WHITE), bold=True)
    body_font = Font(color=_excel_hex(brand.MIDNIGHT))
    wrapped = Alignment(vertical="top", wrap_text=True)

    sheet.freeze_panes = "A2"
    sheet.auto_filter.ref = sheet.dimensions

    for row_index, row in enumerate(sheet.iter_rows(), start=1):
        for cell in row:
            cell.border = cell_border
            cell.alignment = wrapped
            if row_index == 1:
                cell.fill = header_fill
                cell.font = header_font
            else:
                cell.font = body_font
                if row_index % 2 == 0:
                    cell.fill = alt_fill

    for column in sheet.columns:
        letter = get_column_letter(column[0].column)
        max_length = max((len(str(cell.value or "")) for cell in column), default=0)
        sheet.column_dimensions[letter].width = min(max(max_length + 2, 12), 40)

    workbook.save(path)


def export_to_excel(
    data: pd.DataFrame | list | dict,
    output_path: Path | None = None,
    sheet_name: str = "Data",
    prefix: str = "export",
) -> Path:
    """
    Export data to Excel file.

    Args:
        data: DataFrame, list of dicts, or dict
        output_path: Full path or directory (auto-generates filename)
        sheet_name: Excel sheet name
        prefix: Filename prefix if auto-generating

    Returns:
        Path to created Excel file
    """
    # Convert to DataFrame if needed
    if isinstance(data, list):
        df = pd.DataFrame(data)
    elif isinstance(data, dict):
        df = pd.DataFrame([data])
    else:
        df = data

    # Determine output path
    if output_path is None:
        output_path = EXPORTS_EXCEL_DIR

    if output_path.is_dir() or not output_path.suffix:
        output_path.mkdir(parents=True, exist_ok=True)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_path = output_path / f"{prefix}_{timestamp}.xlsx"
    else:
        output_path.parent.mkdir(parents=True, exist_ok=True)

    # Export
    try:
        df.to_excel(output_path, sheet_name=sheet_name, index=False)
        _style_workbook(output_path, sheet_name)
    except Exception as ex:
        audit_event(
            "export_created",
            "failure",
            artifact_type="excel",
            file_path=str(output_path),
            details={"error": str(ex)[:240]},
        )
        raise

    logger.info(f"Exported to Excel: {output_path}")
    audit_event("export_created", "success", artifact_type="excel", file_path=str(output_path))

    return output_path
