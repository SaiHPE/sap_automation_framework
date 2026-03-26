"""
Excel export utilities.
"""
import pandas as pd
from pathlib import Path
from datetime import datetime
from typing import Optional, Union
import logging

from src.utils.audit import audit_event
from src.utils.constants import EXPORTS_EXCEL_DIR

logger = logging.getLogger(__name__)


def export_to_excel(data: Union[pd.DataFrame, list, dict], 
                    output_path: Optional[Path] = None,
                    sheet_name: str = "Data",
                    prefix: str = "export") -> Path:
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
