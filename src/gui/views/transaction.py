"""
Transaction view - Run SAP transactions section.
"""
import flet as ft
from pathlib import Path
import logging
from src.gui import hpe_colors as hpe
from src.services.history_service import add_history_entry
from src.utils.audit import audit_event

logger = logging.getLogger(__name__)


class TransactionView(ft.Container):
    """Transaction runner section with export options."""
    
    def __init__(self, app_page: ft.Page, state):
        super().__init__()
        self._page = app_page
        self.state = state
        self._build()
        
        # Register for connection updates
        self.state.on_connect(self._on_connection_change)
    
    def _build(self):
        """Build the transaction view UI."""
        
        # Transaction dropdown - only implemented transactions
        self.tcode_dropdown = ft.Dropdown(
            label="Transaction",
            options=[
                ft.dropdown.Option(key="SM50", text="SM50 - Work Process Overview"),
                ft.dropdown.Option(key="SM51", text="SM51 - Application Server Overview"),
            ],
            value="SM50",
            width=320,
        )
        
        # Export options
        self.screenshot_check = ft.Checkbox(label="Screenshot", value=True)
        self.pdf_check = ft.Checkbox(label="PDF Report", value=False)
        
        # Run button
        self.run_btn = ft.ElevatedButton(
            content=ft.Row([
                ft.Icon(ft.Icons.PLAY_ARROW, size=18),
                ft.Text("Run Transaction"),
            ], spacing=5, tight=True),
            on_click=self._on_run_click,
            disabled=not self.state.sap_connected,
            height=45,
            width=180,
            style=ft.ButtonStyle(
                bgcolor=hpe.HPE_GREEN,
                color=hpe.WHITE
            )
        )
        
        # Results display
        self.results_text = ft.Text(value="", size=12, color=ft.Colors.GREY_400)
        
        # Layout
        self.content = ft.Column([
            ft.Text("Run Transaction", size=16, weight=ft.FontWeight.W_500),
            ft.Row([
                self.tcode_dropdown,
                self.run_btn,
            ], spacing=20, alignment=ft.MainAxisAlignment.START),
            ft.Row([
                self.screenshot_check,
                self.pdf_check,
            ], spacing=15),
            self.results_text,
        ], spacing=12)
        
        self.padding = 20
        self.bgcolor = ft.Colors.with_opacity(0.05, ft.Colors.WHITE)
        self.border_radius = 10
    
    def _on_connection_change(self):
        """Handle connection state changes."""
        self.run_btn.disabled = not self.state.sap_connected
        self._page.update()
    
    def _on_run_click(self, e):
        """Handle run button click."""
        if not self.state.sap_connected or not self.state.active_connection:
            self.state.set_status("Not connected to SAP", ft.Colors.RED_400)
            return
        
        tcode = self.tcode_dropdown.value
        if not tcode:
            self.state.set_status("Select a transaction", ft.Colors.RED_400)
            return
        
        self.state.set_status(f"Running {tcode}...", ft.Colors.BLUE_400)
        self.state.show_progress(True)
        self._page.update()
        
        excel_path = None
        screenshot_path = None
        pdf_path = None
        error = None
        pythoncom = None
        
        try:
            import pythoncom as pythoncom_module
            import win32com.client
            from src.core.sap_utils import get_session_for_connection

            pythoncom = pythoncom_module
            pythoncom.CoInitialize()
            session, current_user = get_session_for_connection(
                win32com.client,
                self.state.active_connection,
                require_user=True,
            )
            if not session:
                raise RuntimeError("Active SAP session is no longer available. Reconnect and try again.")

            if current_user:
                self.state.current_user = current_user

            audit_event("transaction_start", tcode, "success", user=self.state.current_user)
            
            # Run transaction
            session.StartTransaction(tcode)
            
            import time
            time.sleep(2)  # Wait for screen to load
            
            # Export data based on transaction type
            if tcode == "SM50":
                from src.transactions.sm50 import SM50Transaction
                excel_path = SM50Transaction.run(session)
            elif tcode == "SM51":
                from src.transactions.sm51 import SM51Transaction
                excel_path = SM51Transaction.run(session)
            
            # Screenshot
            if self.screenshot_check.value:
                from src.core.screenshot import capture_sap_window
                screenshot_path = capture_sap_window(prefix=tcode)
            
            # PDF
            if self.pdf_check.value and excel_path:
                from src.export.pdf import create_report
                import pandas as pd
                df = pd.read_excel(excel_path)
                pdf_path = create_report(
                    title=f"SAP {tcode} Report",
                    data=df,
                    prefix=tcode,
                    screenshot_path=screenshot_path
                )
            
            # Success
            outputs = []
            if excel_path:
                outputs.append(f"Excel: {Path(excel_path).name}")
            if screenshot_path:
                outputs.append(f"Screenshot: {Path(screenshot_path).name}")
            if pdf_path:
                outputs.append(f"PDF: {Path(pdf_path).name}")
            
            self.results_text.value = " | ".join(outputs) if outputs else "Completed"
            self.state.set_status(f"✓ {tcode} completed successfully", ft.Colors.GREEN_400)
            audit_event("transaction_end", tcode, "success", user=self.state.current_user)
            
        except Exception as ex:
            logger.exception(f"Transaction {tcode} failed")
            error = str(ex)
            self.state.set_status(f"Error: {error[:50]}", ft.Colors.RED_400)
            self.results_text.value = f"Error: {error}"
            audit_event("transaction_end", tcode, "failure", user=self.state.current_user)
        finally:
            try:
                if pythoncom:
                    pythoncom.CoUninitialize()
            except Exception:
                pass
        
        # Add to history
        self._add_history(tcode, "Success" if not error else "Error", 
                          excel_path, screenshot_path, pdf_path, error)
        
        self.state.show_progress(False)
        self._page.update()
    
    def _add_history(self, tcode: str, status: str, excel=None, screenshot=None, pdf=None, error=None):
        """Add entry to execution history."""
        entry = add_history_entry(
            transaction=tcode,
            status=status,
            excel=excel,
            screenshot=screenshot,
            pdf=pdf,
            error=error,
        )
        self.state.history = [entry] + [item for item in self.state.history if item.get("id") != entry.get("id")]
        self.state.notify_history_update()
