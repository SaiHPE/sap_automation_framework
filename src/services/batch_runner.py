"""
Batch runner - Execute a batch of transactions.
Collects results and generates PDF report.
"""

from dataclasses import dataclass, field
from typing import List, Any, Optional
from pathlib import Path
from datetime import datetime
import time
import logging

from src.services.history_service import add_history_entry
from src.utils.audit import (
    audit_event,
    audit_scope,
    build_audit_context,
    create_audit_session_id,
    create_operation_id,
)

logger = logging.getLogger(__name__)


@dataclass
class TransactionResult:
    """Result of running a single transaction."""

    tcode: str
    status: str  # "success" or "error"
    data: Any = None  # DataFrame or dict
    screenshot_path: Optional[Path] = None
    excel_path: Optional[Path] = None
    error: Optional[str] = None
    duration_seconds: float = 0


@dataclass
class BatchResult:
    """Result of running an entire batch."""

    batch_name: str
    start_time: datetime
    end_time: Optional[datetime] = None
    status: str = "running"  # "running", "success", "partial", "failed"
    transaction_results: List[TransactionResult] = field(default_factory=list)
    pdf_path: Optional[Path] = None
    error: Optional[str] = None

    @property
    def success_count(self) -> int:
        return sum(1 for r in self.transaction_results if r.status == "success")

    @property
    def error_count(self) -> int:
        return sum(1 for r in self.transaction_results if r.status == "error")


def run_batch(
    batch_name: str,
    session=None,
    on_progress=None,
    selected_connection=None,
    trigger_mode: str = "manual",
    audit_session_id: str = "",
) -> BatchResult:
    """
    Execute a batch of transactions.

    Args:
        batch_name: Name of batch to run
        session: SAP session object (if already connected)
        on_progress: Callback function(message, percent) for progress updates

    Returns:
        BatchResult with all transaction results
    """
    from src.config.batches import get_batch
    from src.export.pdf import create_batch_report

    # Initialize COM for this thread (required when called from background threads)
    import pythoncom

    pythoncom.CoInitialize()

    try:
        batch_audit_session_id = audit_session_id or create_audit_session_id()
        batch_operation_id = create_operation_id()
        batch = get_batch(batch_name)
        if not batch:
            audit_event(
                "batch_end",
                "failure",
                batch_name=batch_name,
                audit_session_id=batch_audit_session_id,
                operation_id=batch_operation_id,
                trigger_mode=trigger_mode,
                details={"error": f"Batch '{batch_name}' not found"},
            )
            return BatchResult(
                batch_name=batch_name,
                start_time=datetime.now(),
                end_time=datetime.now(),
                status="failed",
                error=f"Batch '{batch_name}' not found",
            )

        # Get a fresh SAP session in THIS thread (COM objects can't cross threads)
        # The passed session is ignored - it's from a different thread
        session = None
        try:
            import win32com.client
            from src.core.sap_utils import (
                get_first_session,
                get_session_connection_context,
                get_session_for_connection,
            )

            current_user = ""
            if selected_connection:
                session, current_user = get_session_for_connection(
                    win32com.client,
                    selected_connection,
                    require_user=True,
                    allow_ready_session_without_user=True,
                )
            if not session:
                session = get_first_session(win32com.client)
            if session:
                logger.info(f"Got SAP session for batch: {batch_name}")
                current_user = current_user or _session_user(session)
                selected_connection = get_session_connection_context(session, selected_connection)
        except Exception as e:
            logger.warning(f"No SAP session available: {e}")

        if not session:
            audit_event(
                "batch_end",
                "failure",
                batch_name=batch_name,
                audit_session_id=batch_audit_session_id,
                operation_id=batch_operation_id,
                trigger_mode=trigger_mode,
                details={"error": "No SAP session available - please connect to SAP first"},
            )
            return BatchResult(
                batch_name=batch_name,
                start_time=datetime.now(),
                end_time=datetime.now(),
                status="failed",
                error="No SAP session available - please connect to SAP first",
            )

        result = BatchResult(
            batch_name=batch_name,
            start_time=datetime.now(),
        )

        batch_context = build_audit_context(
            connection=selected_connection,
            sap_user=current_user,
            audit_session_id=batch_audit_session_id,
            operation_id=batch_operation_id,
            batch_name=batch_name,
            trigger_mode=trigger_mode,
        )

        with audit_scope(batch_context):
            logger.info(
                f"Starting batch '{batch_name}' with {len(batch.transactions)} transactions"
            )
            audit_event("batch_start", "started")

            if on_progress:
                on_progress(f"Starting batch {batch_name}...", 0)

            total = len(batch.transactions)

            for i, tcode in enumerate(batch.transactions):
                percent = int((i / total) * 100)

                if on_progress:
                    on_progress(f"Running {tcode} ({i + 1}/{total})...", percent)

                with audit_scope(transaction_code=tcode):
                    tx_result = _run_single_transaction(tcode, session)

                result.transaction_results.append(tx_result)

                _add_to_history(
                    tcode=tcode,
                    status="Success" if tx_result.status == "success" else "Error",
                    excel=tx_result.excel_path,
                    screenshot=tx_result.screenshot_path,
                    pdf=result.pdf_path,
                    error=tx_result.error,
                    batch_name=batch_name,
                )

                if tx_result.status == "error":
                    logger.warning(f"Transaction {tcode} failed: {tx_result.error}")

            result.end_time = datetime.now()

            if result.error_count == 0:
                result.status = "success"
            elif result.success_count == 0:
                result.status = "failed"
            else:
                result.status = "partial"

            if on_progress:
                on_progress("Generating PDF report...", 90)

            try:
                result.pdf_path = create_batch_report(result)
                logger.info(f"Generated PDF report: {result.pdf_path}")
            except Exception as e:
                logger.error(f"Failed to generate PDF: {e}")

            if on_progress:
                on_progress("Batch complete!", 100)

            logger.info(
                f"Batch '{batch_name}' completed: {result.status} "
                f"({result.success_count}/{total} successful)"
            )
            audit_event("batch_end", "failure" if result.status == "failed" else result.status)

            return result

    finally:
        # Clean up COM for this thread
        pythoncom.CoUninitialize()


def _run_single_transaction(tcode: str, session) -> TransactionResult:
    """Run a single transaction and collect results."""
    from src.core.screenshot import capture_sap_window
    from src.transactions.sm50 import SM50Transaction

    start_time = time.time()
    result = TransactionResult(tcode=tcode, status="error")

    try:
        if not session:
            result.error = "No SAP session"
            audit_event("transaction_end", "failure", details={"error": result.error})
            return result

        audit_event("transaction_start", "started")

        session.StartTransaction(tcode)
        time.sleep(2)  # Wait for screen to load

        try:
            result.screenshot_path = capture_sap_window(prefix=tcode)
        except Exception as e:
            logger.warning(f"Screenshot failed for {tcode}: {e}")

        if tcode == "SM50":
            try:
                result.excel_path = SM50Transaction.run(session)
                import pandas as pd

                if result.excel_path and result.excel_path.exists():
                    result.data = pd.read_excel(result.excel_path)
            except Exception as e:
                logger.warning(f"Data extraction failed for {tcode}: {e}")

        elif tcode == "SM51":
            try:
                from src.transactions.sm51 import SM51Transaction

                result.excel_path = SM51Transaction.run(session)
                import pandas as pd

                if result.excel_path and result.excel_path.exists():
                    result.data = pd.read_excel(result.excel_path)
            except Exception as e:
                logger.warning(f"Data extraction failed for {tcode}: {e}")

        elif tcode == "ST06":
            try:
                from src.transactions.st06 import ST06Transaction

                result.excel_path = ST06Transaction.run(session)
                import pandas as pd

                if result.excel_path and result.excel_path.exists():
                    result.data = pd.read_excel(result.excel_path)
            except Exception as e:
                logger.warning(f"Data extraction failed for {tcode}: {e}")

        result.status = "success"
        audit_event("transaction_end", "success")

    except Exception as e:
        result.error = str(e)
        logger.error(f"Transaction {tcode} failed: {e}")
        audit_event("transaction_end", "failure", details={"error": result.error[:240]})

    result.duration_seconds = time.time() - start_time
    return result


def _add_to_history(
    tcode: str, status: str, excel=None, screenshot=None, pdf=None, error=None, batch_name=None
):
    """Add entry to execution history."""
    add_history_entry(
        transaction=tcode,
        status=status,
        excel=excel,
        screenshot=screenshot,
        pdf=pdf,
        error=error,
        batch_name=batch_name,
    )
    logger.info(f"Added to history: {tcode} ({status})")


def _session_user(session) -> str:
    """Return the SAP user for a live session when available."""
    try:
        return (getattr(getattr(session, "Info"), "User", "") or "").strip()
    except Exception:
        return ""
