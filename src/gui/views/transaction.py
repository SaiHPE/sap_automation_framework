"""
Transaction view - Run SAP transactions section.
"""
import flet as ft
from pathlib import Path
from datetime import datetime
import logging
from src.gui import hpe_colors as hpe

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
        if not self.state.sap_connected or not self.state.session:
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
        
        try:
            session = self.state.session
            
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
            
        except Exception as ex:
            logger.exception(f"Transaction {tcode} failed")
            error = str(ex)
            self.state.set_status(f"Error: {error[:50]}", ft.Colors.RED_400)
            self.results_text.value = f"Error: {error}"
        
        # Add to history
        self._add_history(tcode, "Success" if not error else "Error", 
                          excel_path, screenshot_path, pdf_path, error)
        
        self.state.show_progress(False)
        self._page.update()
    
    def _add_history(self, tcode: str, status: str, excel=None, screenshot=None, pdf=None, error=None):
        """Add entry to execution history."""
        from src.config.loader import load_json, save_json, get_config_path
        
        entry = {
            "timestamp": datetime.now().isoformat(),
            "transaction": tcode,
            "status": status,
            "excel": str(excel) if excel else "",
            "screenshot": str(screenshot) if screenshot else "",
            "pdf": str(pdf) if pdf else "",
            "error": error or ""
        }
        
        history_file = get_config_path("execution_history.json")
        history = load_json(history_file, [])
        history.insert(0, entry)
        history = history[:100]  # Keep last 100
        save_json(history_file, history)
        
        self.state.history = history
        self.state.notify_history_update()
