"""
SM50 Process Monitor - SAP Work Process Overview.
Extracts work process data from SM50 transaction using SAP's native export.
"""
from pathlib import Path
import pandas as pd
import time
import logging
import os
import glob

from src.utils.constants import EXPORTS_EXCEL_DIR

logger = logging.getLogger(__name__)

# SM50 table element paths (SAP GUI structure varies)
TABLE_PATHS = [
    "wnd[0]/usr/cntlGRID1/shellcont/shell/shellcont[1]/shell/shellcont[1]/shell",
    "wnd[0]/usr/cntlGRID1/shellcont/shell/shellcont[1]/shell",
    "wnd[0]/usr/cntlGRID1/shellcont/shell",
    "wnd[0]/usr/cntlCONTAINER/shellcont/shell",
]


class SM50Transaction:
    """SM50 Work Process Monitor transaction handler."""
    
    @staticmethod
    def run(session) -> Path:
        """
        Run SM50 transaction and export data to Excel using SAP native export.
        
        Args:
            session: win32com SAP session object
        
        Returns:
            Path to exported Excel file
        """
        from src.export.excel import export_to_excel
        
        # Wait for screen to load
        time.sleep(2)
        
        # Try to use SAP's native export first (most reliable)
        export_path = SM50Transaction._try_native_export(session)
        if export_path:
            return export_path
        
        # Fallback: Manual extraction from grid
        logger.info("Native export failed, trying manual extraction...")
        return SM50Transaction._manual_extract(session)
    
    @staticmethod
    def _try_native_export(session) -> Path:
        """Use SAP's native Ctrl+Shift+F7 export to spreadsheet."""
        try:
            output_dir = EXPORTS_EXCEL_DIR
            output_dir.mkdir(parents=True, exist_ok=True)
            
            timestamp = time.strftime("%Y%m%d_%H%M%S")
            export_file = output_dir / f"SM50_{timestamp}.xlsx"
            
            # Find the grid control
            shell = None
            for path in TABLE_PATHS:
                try:
                    shell = session.FindById(path)
                    if shell:
                        logger.info(f"Found SM50 table at: {path}")
                        break
                except:
                    continue
            
            if not shell:
                logger.warning("Could not find SM50 grid for native export")
                return None
            
            # Select all rows
            shell.SelectAll()
            time.sleep(0.5)
            
            # Use context menu to export
            # Press Ctrl+Shift+F7 for spreadsheet export (or use menu)
            shell.ContextMenu()
            time.sleep(0.3)
            shell.SelectContextMenuItem("&XXL")  # Export to spreadsheet
            time.sleep(1)
            
            # Handle export dialog
            try:
                export_dialog = session.FindById("wnd[1]")
                if export_dialog:
                    # Set export path
                    path_field = session.FindById("wnd[1]/usr/ctxtDY_PATH")
                    file_field = session.FindById("wnd[1]/usr/ctxtDY_FILENAME")
                    
                    path_field.Text = str(output_dir.absolute())
                    file_field.Text = f"SM50_{timestamp}.xlsx"
                    
                    # Click Replace/OK button
                    session.FindById("wnd[1]/tbar[0]/btn[11]").Press()
                    time.sleep(2)
                    
                    if export_file.exists():
                        logger.info(f"Native export successful: {export_file}")
                        return export_file
            except Exception as e:
                logger.warning(f"Export dialog handling failed: {e}")
            
            return None
            
        except Exception as e:
            logger.warning(f"Native export failed: {e}")
            return None
    
    @staticmethod
    def _manual_extract(session) -> Path:
        """Manually extract data from SAP grid cell by cell."""
        from src.export.excel import export_to_excel
        
        # Find the table
        shell = None
        for path in TABLE_PATHS:
            try:
                shell = session.FindById(path)
                if shell:
                    logger.info(f"Found SM50 table at: {path}")
                    break
            except:
                continue
        
        if not shell:
            raise RuntimeError("Could not find SM50 table")
        
        # Get dimensions
        row_count = shell.RowCount
        
        # Get column info using ColumnOrder (correct method for ALV grids)
        try:
            column_order = shell.ColumnOrder
            columns = list(column_order) if column_order else []
            logger.info(f"Columns from ColumnOrder: {columns}")
        except:
            columns = []
        
        if not columns:
            # Try alternative: get columns from first row key names
            try:
                col_count = shell.ColumnCount
                columns = []
                for i in range(col_count):
                    try:
                        # Try to get column title
                        col_id = shell.GetColumnKey(i) if hasattr(shell, 'GetColumnKey') else f"COL{i}"
                        columns.append(col_id)
                    except:
                        columns.append(f"Col{i}")
            except:
                columns = [f"Col{i}" for i in range(17)]  # SM50 typically has ~17 columns
        
        logger.info(f"SM50 table: {row_count} rows, {len(columns)} columns")
        logger.info(f"Column names: {columns}")
        
        # Extract data using column names
        data = []
        visible_rows = min(row_count, 200)  # Limit to 200 rows
        
        for row in range(visible_rows):
            row_data = {}
            for col_name in columns:
                try:
                    # GetCellValue takes (row, column_name) for ALV grids
                    value = shell.GetCellValue(row, col_name)
                    row_data[col_name] = value if value else ""
                except Exception as e:
                    row_data[col_name] = ""
            
            # Only add non-empty rows
            if any(v for v in row_data.values()):
                data.append(row_data)
        
        if not data:
            logger.warning("No data extracted from SM50 - trying alternative method")
            # Try clipboard method as last resort
            data = SM50Transaction._clipboard_extract(shell)
        
        df = pd.DataFrame(data)
        logger.info(f"Extracted {len(df)} rows from SM50")
        
        # Export to Excel
        return export_to_excel(df, EXPORTS_EXCEL_DIR, prefix="SM50")
    
    @staticmethod
    def _clipboard_extract(shell) -> list:
        """Extract data using clipboard (Ctrl+C from grid)."""
        import subprocess
        
        try:
            # Select all and copy
            shell.SelectAll()
            time.sleep(0.3)
            shell.ContextMenu()
            time.sleep(0.2)
            shell.SelectContextMenuItem("&COPY")  # Copy
            time.sleep(0.5)
            
            # Get clipboard content
            result = subprocess.run(['powershell', '-command', 'Get-Clipboard'], 
                                  capture_output=True, text=True)
            clipboard_text = result.stdout.strip()
            
            if clipboard_text:
                lines = clipboard_text.split('\n')
                if len(lines) > 1:
                    headers = lines[0].split('\t')
                    data = []
                    for line in lines[1:]:
                        values = line.split('\t')
                        if len(values) == len(headers):
                            data.append(dict(zip(headers, values)))
                    logger.info(f"Clipboard extract got {len(data)} rows")
                    return data
        except Exception as e:
            logger.warning(f"Clipboard extract failed: {e}")
        
        return []
