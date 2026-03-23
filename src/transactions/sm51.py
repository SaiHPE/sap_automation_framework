"""
SM51 Application Server Overview - SAP Instance List.
Extracts application server data from SM51 transaction.
"""
from pathlib import Path
import pandas as pd
import time
import logging

from src.utils.constants import EXPORTS_EXCEL_DIR

logger = logging.getLogger(__name__)

# SM51 table element paths
TABLE_PATHS = [
    "wnd[0]/usr/cntlGRID1/shellcont/shell/shellcont[1]/shell",
    "wnd[0]/usr/cntlGRID1/shellcont/shell",
    "wnd[0]/usr/cntlCONTAINER/shellcont/shell",
    "wnd[0]/usr/lbl[1,4]",  # SM51 may use simple list
]


class SM51Transaction:
    """SM51 Application Server Overview transaction handler."""
    
    @staticmethod
    def run(session) -> Path:
        """
        Run SM51 transaction and export server list to Excel.
        
        Based on VBS reference:
            session.findById("wnd[0]/tbar[1]/btn[16]").press  -- List view
            session.findById("wnd[1]/tbar[0]/btn[20]").press  -- Export
            session.findById("wnd[1]/tbar[0]/btn[0]").press   -- Confirm
        
        Args:
            session: win32com SAP session object
        
        Returns:
            Path to exported Excel file
        """
        from src.export.excel import export_to_excel
        
        # Wait for screen to load
        time.sleep(2)
        
        # Try VBS-style export first (based on user's recording)
        export_path = SM51Transaction._try_vbs_export(session)
        if export_path:
            return export_path
        
        # Fallback: Try native SAP grid export
        export_path = SM51Transaction._try_native_export(session)
        if export_path:
            return export_path
        
        # Last resort: Manual extraction
        logger.info("Automated exports failed, trying manual extraction...")
        return SM51Transaction._manual_extract(session)
    
    @staticmethod
    def _try_vbs_export(session) -> Path:
        """Use VBS-style button presses for export."""
        try:
            output_dir = EXPORTS_EXCEL_DIR
            output_dir.mkdir(parents=True, exist_ok=True)
            
            timestamp = time.strftime("%Y%m%d_%H%M%S")
            export_file = output_dir / f"SM51_{timestamp}.xlsx"
            
            # Press List button (btn[16]) on toolbar
            try:
                session.FindById("wnd[0]/tbar[1]/btn[16]").Press()
                logger.info("SM51: Pressed List button (btn[16])")
                time.sleep(1)
            except Exception as e:
                logger.warning(f"List button not found: {e}")
                # Try alternative list buttons
                for btn_id in ["btn[17]", "btn[15]", "btn[8]"]:
                    try:
                        session.FindById(f"wnd[0]/tbar[1]/{btn_id}").Press()
                        logger.info(f"SM51: Pressed alternative button ({btn_id})")
                        time.sleep(1)
                        break
                    except:
                        continue
            
            # Press Export button (btn[20]) on popup
            try:
                session.FindById("wnd[1]/tbar[0]/btn[20]").Press()
                logger.info("SM51: Pressed Export button (btn[20])")
                time.sleep(1)
            except Exception as e:
                logger.warning(f"Export button not found on popup: {e}")
                return None
            
            # Handle export dialog or confirm button (btn[0])
            try:
                # Check if there's a file path dialog
                try:
                    path_field = session.FindById("wnd[1]/usr/ctxtDY_PATH")
                    file_field = session.FindById("wnd[1]/usr/ctxtDY_FILENAME")
                    
                    path_field.Text = str(output_dir.absolute())
                    file_field.Text = f"SM51_{timestamp}.xlsx"
                    
                    session.FindById("wnd[1]/tbar[0]/btn[11]").Press()  # Replace/Save
                    logger.info("SM51: Set export path and saved")
                    time.sleep(2)
                    
                    if export_file.exists():
                        logger.info(f"SM51 VBS export successful: {export_file}")
                        return export_file
                except:
                    pass
                
                # Try confirm button
                session.FindById("wnd[1]/tbar[0]/btn[0]").Press()
                logger.info("SM51: Pressed Confirm button (btn[0])")
                time.sleep(1)
                
            except Exception as e:
                logger.warning(f"Confirm dialog failed: {e}")
            
            return None
            
        except Exception as e:
            logger.warning(f"VBS-style export failed: {e}")
            return None
    
    @staticmethod
    def _try_native_export(session) -> Path:
        """Use SAP's native grid export (Ctrl+Shift+F7)."""
        try:
            output_dir = EXPORTS_EXCEL_DIR
            output_dir.mkdir(parents=True, exist_ok=True)
            
            timestamp = time.strftime("%Y%m%d_%H%M%S")
            export_file = output_dir / f"SM51_{timestamp}.xlsx"
            
            # Find the grid control
            shell = None
            for path in TABLE_PATHS:
                try:
                    shell = session.FindById(path)
                    if shell and hasattr(shell, 'SelectAll'):
                        logger.info(f"Found SM51 table at: {path}")
                        break
                except:
                    continue
            
            if not shell:
                logger.warning("Could not find SM51 grid for native export")
                return None
            
            # Select all and export via context menu
            shell.SelectAll()
            time.sleep(0.5)
            
            shell.ContextMenu()
            time.sleep(0.3)
            shell.SelectContextMenuItem("&XXL")  # Export to spreadsheet
            time.sleep(1)
            
            # Handle export dialog
            try:
                path_field = session.FindById("wnd[1]/usr/ctxtDY_PATH")
                file_field = session.FindById("wnd[1]/usr/ctxtDY_FILENAME")
                
                path_field.Text = str(output_dir.absolute())
                file_field.Text = f"SM51_{timestamp}.xlsx"
                
                session.FindById("wnd[1]/tbar[0]/btn[11]").Press()
                time.sleep(2)
                
                if export_file.exists():
                    logger.info(f"SM51 native export successful: {export_file}")
                    return export_file
            except Exception as e:
                logger.warning(f"Export dialog handling failed: {e}")
            
            return None
            
        except Exception as e:
            logger.warning(f"Native export failed: {e}")
            return None
    
    @staticmethod
    def _manual_extract(session) -> Path:
        """Manually extract data from SAP screen or grid."""
        from src.export.excel import export_to_excel
        
        # Find the table
        shell = None
        for path in TABLE_PATHS:
            try:
                shell = session.FindById(path)
                if shell and hasattr(shell, 'RowCount'):
                    logger.info(f"Found SM51 table at: {path}")
                    break
            except:
                continue
        
        if not shell:
            # SM51 might show a simple list - try to read text elements
            logger.warning("SM51 grid not found - trying text extraction")
            return SM51Transaction._text_extract(session)
        
        # Get dimensions
        row_count = shell.RowCount
        
        # Get column names
        try:
            column_order = shell.ColumnOrder
            columns = list(column_order) if column_order else []
        except:
            columns = []
        
        if not columns:
            try:
                col_count = shell.ColumnCount
                columns = [f"Col{i}" for i in range(col_count)]
            except:
                columns = ["Server", "Instance", "Host", "Status", "Type"]
        
        logger.info(f"SM51 table: {row_count} rows, {len(columns)} columns")
        
        # Extract data
        data = []
        for row in range(min(row_count, 100)):
            row_data = {}
            for col_name in columns:
                try:
                    value = shell.GetCellValue(row, col_name)
                    row_data[col_name] = value if value else ""
                except:
                    row_data[col_name] = ""
            
            if any(v for v in row_data.values()):
                data.append(row_data)
        
        if not data:
            # Try clipboard as fallback
            data = SM51Transaction._clipboard_extract(shell)
        
        df = pd.DataFrame(data)
        logger.info(f"Extracted {len(df)} rows from SM51")
        
        return export_to_excel(df, EXPORTS_EXCEL_DIR, prefix="SM51")
    
    @staticmethod
    def _text_extract(session) -> Path:
        """Extract data from simple text screen."""
        from src.export.excel import export_to_excel
        
        data = []
        
        # SM51 shows server list - try to read text labels
        for row in range(1, 20):
            try:
                # Try to read text elements at different positions
                server_info = {}
                for col in range(1, 10):
                    try:
                        elem = session.FindById(f"wnd[0]/usr/lbl[{col},{row}]")
                        if elem and elem.Text:
                            server_info[f"Col{col}"] = elem.Text.strip()
                    except:
                        continue
                
                if server_info:
                    data.append(server_info)
            except:
                continue
        
        if data:
            df = pd.DataFrame(data)
            logger.info(f"Text extraction got {len(df)} rows from SM51")
            return export_to_excel(df, EXPORTS_EXCEL_DIR, prefix="SM51")
        
        # Return empty data file
        df = pd.DataFrame([{"Status": "No data extracted", "Message": "SM51 screen format not recognized"}])
        return export_to_excel(df, EXPORTS_EXCEL_DIR, prefix="SM51")
    
    @staticmethod
    def _clipboard_extract(shell) -> list:
        """Extract data using clipboard."""
        import subprocess
        
        try:
            shell.SelectAll()
            time.sleep(0.3)
            shell.ContextMenu()
            time.sleep(0.2)
            shell.SelectContextMenuItem("&COPY")
            time.sleep(0.5)
            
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
                    logger.info(f"SM51 clipboard extract got {len(data)} rows")
                    return data
        except Exception as e:
            logger.warning(f"Clipboard extract failed: {e}")
        
        return []
