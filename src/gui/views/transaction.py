"""
Transaction view - Run SAP transactions section.
"""

from pathlib import Path
import logging
import threading
import time

import flet as ft

from src.gui import hpe_colors as hpe
from src.gui.components.common import (
    InlineStatus,
    apply_panel_style,
    build_action_content,
    build_empty_state,
    build_section_header,
    set_action_button_busy,
)
from src.gui.layout import DASHBOARD_BREAKPOINTS
from src.services.history_service import add_history_entry
from src.transactions.registry import SUPPORTED_TRANSACTIONS, run_transaction
from src.utils.audit import audit_event, audit_scope, build_audit_context, create_operation_id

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
        self.tcode_dropdown = ft.Dropdown(
            label="Transaction",
            options=[
                ft.dropdown.Option(key=item.code, text=item.option_text)
                for item in SUPPORTED_TRANSACTIONS
            ],
            value=SUPPORTED_TRANSACTIONS[0].code,
            expand=True,
        )

        self.screenshot_check = ft.Checkbox(label="Capture screenshot", value=True)
        self.pdf_check = ft.Checkbox(label="Generate PDF report", value=False)

        self.run_btn = ft.ElevatedButton(
            content=build_action_content(ft.Icons.PLAY_ARROW, "Run Transaction"),
            on_click=self._on_run_click,
            disabled=not self.state.sap_connected,
            width=220,
            style=ft.ButtonStyle(
                bgcolor=hpe.HPE_GREEN,
                color=hpe.WHITE,
                padding=ft.Padding.symmetric(horizontal=20, vertical=16),
                shape=ft.RoundedRectangleBorder(radius=12),
            ),
        )

        self.connection_hint = ft.Text(
            "Connect to SAP to enable transaction execution.",
            size=12,
            color=hpe.TEXT_SECONDARY,
            max_lines=2,
            overflow=ft.TextOverflow.ELLIPSIS,
        )
        self.inline_status = InlineStatus("", "neutral")
        self.results_header = ft.Text("Last Run Output", size=13, weight=ft.FontWeight.W_600)
        self.results_body = ft.Column(
            [
                build_empty_state(
                    ft.Icons.INSERT_CHART_OUTLINED,
                    "No transaction run yet",
                    "Run SM50, SM51, ST06, or DB02 to generate Excel, screenshot, and optional PDF outputs.",
                )
            ],
            spacing=8,
            tight=True,
        )

        control_row = ft.ResponsiveRow(
            controls=[
                ft.Container(
                    content=self.tcode_dropdown,
                    col={
                        ft.ResponsiveRowBreakpoint.XS: 12,
                        ft.ResponsiveRowBreakpoint.MD: 12,
                        ft.ResponsiveRowBreakpoint.XL: 7,
                    },
                ),
                ft.Container(
                    content=self.run_btn,
                    alignment=ft.Alignment.CENTER_RIGHT,
                    col={
                        ft.ResponsiveRowBreakpoint.XS: 12,
                        ft.ResponsiveRowBreakpoint.MD: 12,
                        ft.ResponsiveRowBreakpoint.XL: 5,
                    },
                ),
            ],
            columns=12,
            breakpoints=DASHBOARD_BREAKPOINTS,
            spacing={
                ft.ResponsiveRowBreakpoint.XS: 12,
                ft.ResponsiveRowBreakpoint.MD: 14,
                ft.ResponsiveRowBreakpoint.XL: 16,
            },
            run_spacing=14,
        )

        options_row = ft.Row(
            controls=[self.screenshot_check, self.pdf_check],
            spacing=20,
            run_spacing=12,
            wrap=True,
        )

        self.content = ft.Column(
            [
                build_section_header(
                    "Run Transaction",
                    "Execute the supported monitoring transactions without changing the existing SAP automation flow.",
                ),
                self.connection_hint,
                control_row,
                options_row,
                self.inline_status,
                ft.Divider(height=10),
                self.results_header,
                self.results_body,
            ],
            spacing=14,
            tight=True,
        )

        apply_panel_style(self)

    def _set_local_status(self, message: str, color: str, tone: str):
        """Update local and footer status together."""
        self.inline_status.set_state(message, tone)
        self.state.set_status(message, color)

    def _set_results(self, excel=None, screenshot=None, pdf=None, error=None):
        """Render the result summary card."""
        self.results_body.controls.clear()

        if error:
            self.results_body.controls.append(
                ft.Container(
                    content=ft.Column(
                        [
                            ft.Text(
                                "Run failed", size=13, weight=ft.FontWeight.W_600, color=hpe.ERROR
                            ),
                            ft.Text(error, size=12, color=hpe.TEXT_SECONDARY),
                        ],
                        spacing=6,
                    ),
                    padding=ft.Padding.all(14),
                    border_radius=14,
                    bgcolor=ft.Colors.with_opacity(0.10, hpe.ERROR),
                    border=ft.border.all(1, ft.Colors.with_opacity(0.16, hpe.ERROR)),
                )
            )
            return

        outputs = []
        if excel:
            outputs.append((ft.Icons.TABLE_CHART, "Excel export", Path(excel).name))
        if screenshot:
            outputs.append((ft.Icons.PHOTO_LIBRARY_OUTLINED, "Screenshot", Path(screenshot).name))
        if pdf:
            outputs.append((ft.Icons.PICTURE_AS_PDF, "PDF report", Path(pdf).name))

        if not outputs:
            self.results_body.controls.append(
                build_empty_state(
                    ft.Icons.CHECK_CIRCLE_OUTLINE,
                    "Run completed",
                    "This transaction completed without creating any managed output files.",
                )
            )
            return

        for icon, label, value in outputs:
            self.results_body.controls.append(
                ft.Container(
                    content=ft.Row(
                        [
                            ft.Icon(icon, size=18, color=hpe.HPE_GREEN),
                            ft.Column(
                                [
                                    ft.Text(label, size=12, weight=ft.FontWeight.W_600),
                                    ft.Text(
                                        value,
                                        size=11,
                                        color=hpe.TEXT_SECONDARY,
                                        max_lines=1,
                                        overflow=ft.TextOverflow.ELLIPSIS,
                                        tooltip=value,
                                    ),
                                ],
                                spacing=3,
                                expand=True,
                            ),
                        ],
                        spacing=10,
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    ),
                    padding=ft.Padding.symmetric(horizontal=12, vertical=10),
                    border_radius=14,
                    bgcolor=ft.Colors.with_opacity(0.05, hpe.WHITE),
                    border=ft.border.all(1, ft.Colors.with_opacity(0.10, hpe.WHITE)),
                )
            )

    def _on_connection_change(self):
        """Handle connection state changes."""
        self.run_btn.disabled = not self.state.sap_connected
        self.connection_hint.value = (
            f"Connected as {self.state.current_user or 'SAP user'}."
            if self.state.sap_connected
            else "Connect to SAP to enable transaction execution."
        )
        self._page.update()

    def _set_run_button_busy(self, busy: bool, tcode: str = ""):
        """Apply clear visual feedback while a transaction is running."""
        busy_label = f"Running {tcode}..." if busy and tcode else "Running..."
        set_action_button_busy(
            self.run_btn,
            busy=busy,
            icon=ft.Icons.PLAY_ARROW,
            label="Run Transaction",
            busy_label=busy_label,
        )

    def _on_run_click(self, e):
        """Handle run button click."""
        if not self.state.sap_connected or not self.state.active_connection:
            self._set_local_status("Not connected to SAP", hpe.ERROR, "error")
            return

        tcode = self.tcode_dropdown.value
        if not tcode:
            self._set_local_status("Select a transaction to run", hpe.ERROR, "error")
            return

        self._set_local_status(f"Starting {tcode}...", hpe.CYAN, "info")
        self.state.show_progress(True)
        self._set_run_button_busy(True, tcode)
        self._page.update()

        worker = threading.Thread(
            target=self._run_transaction_worker,
            args=(tcode, bool(self.screenshot_check.value), bool(self.pdf_check.value)),
            daemon=True,
        )
        worker.start()

    def _run_transaction_worker(
        self,
        tcode: str,
        capture_screenshot: bool,
        generate_pdf: bool,
    ):
        """Execute a transaction off the UI thread so feedback remains responsive."""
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
                allow_ready_session_without_user=True,
            )
            if not session:
                raise RuntimeError(
                    "Active SAP session is no longer available. Reconnect and try again."
                )

            if current_user:
                self.state.current_user = current_user

            operation_id = create_operation_id()
            context = build_audit_context(
                connection=self.state.active_connection,
                sap_user=self.state.current_user,
                audit_session_id=self.state.audit_session_id,
                operation_id=operation_id,
                transaction_code=tcode,
                trigger_mode="manual",
            )

            with audit_scope(context):
                audit_event("transaction_start", "started")
                self._set_local_status(f"Running {tcode} in SAP...", hpe.CYAN, "info")
                self._page.update()
                session.StartTransaction(tcode)
                time.sleep(2)
                excel_path = run_transaction(tcode, session)
                if capture_screenshot:
                    from src.core.screenshot import capture_sap_window

                    self._set_local_status(
                        f"{tcode} exported. Capturing screenshot...", hpe.CYAN, "info"
                    )
                    self._page.update()
                    screenshot_path = capture_sap_window(prefix=tcode)

                if generate_pdf and excel_path:
                    from src.export.pdf import create_report
                    import pandas as pd

                    self._set_local_status(f"{tcode} exported. Generating PDF...", hpe.CYAN, "info")
                    self._page.update()
                    df = pd.read_excel(excel_path)
                    pdf_path = create_report(
                        title=f"SAP {tcode} Report",
                        data=df,
                        prefix=tcode,
                        screenshot_path=screenshot_path,
                    )

            self._set_results(excel_path, screenshot_path, pdf_path)
            self._set_local_status(f"{tcode} completed successfully", hpe.HPE_GREEN, "success")
            audit_event(
                "transaction_end",
                "success",
                **build_audit_context(
                    connection=self.state.active_connection,
                    sap_user=self.state.current_user,
                    audit_session_id=self.state.audit_session_id,
                    operation_id=operation_id,
                    transaction_code=tcode,
                    trigger_mode="manual",
                ).to_payload(),
            )

        except Exception as ex:
            logger.exception(f"Transaction {tcode} failed")
            error = str(ex)
            self._set_results(error=error)
            self._set_local_status(f"Run failed: {error[:80]}", hpe.ERROR, "error")
            audit_event(
                "transaction_end",
                "failure",
                **build_audit_context(
                    connection=self.state.active_connection,
                    sap_user=self.state.current_user,
                    audit_session_id=self.state.audit_session_id,
                    operation_id=locals().get("operation_id", ""),
                    transaction_code=tcode,
                    trigger_mode="manual",
                ).to_payload(),
                details={"error": error[:240]},
            )
        finally:
            try:
                if pythoncom:
                    pythoncom.CoUninitialize()
            except Exception:
                pass

        self._add_history(
            tcode,
            "Success" if not error else "Error",
            excel_path,
            screenshot_path,
            pdf_path,
            error,
        )

        self.state.show_progress(False)
        self._set_run_button_busy(False)
        self.run_btn.disabled = not self.state.sap_connected
        self._page.update()

    def _add_history(
        self, tcode: str, status: str, excel=None, screenshot=None, pdf=None, error=None
    ):
        """Add entry to execution history."""
        entry = add_history_entry(
            transaction=tcode,
            status=status,
            excel=excel,
            screenshot=screenshot,
            pdf=pdf,
            error=error,
        )
        self.state.history = [entry] + [
            item for item in self.state.history if item.get("id") != entry.get("id")
        ]
        self.state.notify_history_update()
