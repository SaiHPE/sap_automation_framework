"""PDF report generation."""

from __future__ import annotations

import logging
from datetime import datetime
from pathlib import Path

import pandas as pd
from reportlab.lib import colors as reportlab_colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle, StyleSheet1, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import (
    Flowable,
    Image,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from src.domain.models import BatchRunResult
from src.utils import brand_palette as brand
from src.utils.audit import audit_event
from src.utils.constants import EXPORTS_PDF_DIR

logger = logging.getLogger(__name__)


def _pdf_color(hex_value: str) -> reportlab_colors.Color:
    return reportlab_colors.HexColor(hex_value)


PDF_TEXT = _pdf_color(brand.MIDNIGHT)
PDF_MUTED = _pdf_color(brand.CARBON)
PDF_BORDER = _pdf_color(brand.DARK_CLOUD)
PDF_HEADER_BG = _pdf_color(brand.HPE_GREEN)
PDF_HEADER_TEXT = _pdf_color(brand.WHITE)
PDF_ROW_PRIMARY = _pdf_color(brand.WHITE)
PDF_ROW_SECONDARY = _pdf_color(brand.LIGHT_CLOUD)
PDF_SUMMARY_LABEL_BG = _pdf_color(brand.CLOUD)
PDF_SUMMARY_VALUE_BG = _pdf_color(brand.WHITE)
PDF_SUCCESS = _pdf_color(brand.HPE_GREEN)
PDF_ERROR = _pdf_color(brand.PURPLE)
PDF_TITLE = _pdf_color(brand.HPE_GREEN)
PDF_SECTION = _pdf_color(brand.BLUE)


def _brand_styles() -> StyleSheet1:
    styles = getSampleStyleSheet()
    styles["Normal"].textColor = PDF_TEXT
    styles["Italic"].textColor = PDF_MUTED
    styles["Heading3"].textColor = PDF_SECTION
    styles["Heading3"].spaceAfter = 8
    return styles


def _normalize_dataframe(data: pd.DataFrame | list | dict) -> pd.DataFrame:
    """Convert report input to a clean string DataFrame."""
    if isinstance(data, list):
        df = pd.DataFrame(data)
    elif isinstance(data, dict):
        df = pd.DataFrame([data])
    else:
        df = data.copy()

    if df.empty:
        return df

    df = df.fillna("")
    df = df.astype(str)
    df = df.replace("nan", "")
    df = df.replace("None", "")
    return df


def _chunk_dataframe_columns(
    df: pd.DataFrame, available_width: float, sample_rows: int = 25
) -> list[tuple[list[str], list[float]]]:
    """Split wide DataFrame columns into page-friendly chunks."""
    if df.empty:
        return []

    estimated_widths: list[float] = []
    for column in df.columns:
        samples = [str(column)] + df[column].head(sample_rows).astype(str).tolist()
        max_len = max((len(value) for value in samples), default=0)
        width = min(max(54 + (max_len * 4.2), 60), 180)
        estimated_widths.append(width)

    chunks: list[tuple[list[str], list[float]]] = []
    index = 0
    columns = [str(column) for column in df.columns]

    while index < len(columns):
        chunk_columns: list[str] = []
        chunk_widths: list[float] = []
        current_width = 0.0

        while index < len(columns):
            next_width = estimated_widths[index]
            would_overflow = chunk_columns and (current_width + next_width > available_width)
            if would_overflow:
                break

            chunk_columns.append(columns[index])
            chunk_widths.append(next_width)
            current_width += next_width
            index += 1

        if not chunk_columns:
            chunk_columns.append(columns[index])
            chunk_widths.append(min(max(available_width, 60), 180))
            index += 1

        total_width = sum(chunk_widths)
        if total_width > available_width:
            scale = available_width / total_width
            chunk_widths = [max(52, width * scale) for width in chunk_widths]

        chunks.append((chunk_columns, chunk_widths))

    return chunks


def _build_data_table(table_data: list[list[str]], col_widths: list[float]) -> Table:
    """Create a styled report table with repeatable headers."""
    table = Table(table_data, colWidths=col_widths, repeatRows=1)
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), PDF_HEADER_BG),
                ("TEXTCOLOR", (0, 0), (-1, 0), PDF_HEADER_TEXT),
                ("ALIGN", (0, 0), (-1, -1), "LEFT"),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, 0), 8),
                ("FONTSIZE", (0, 1), (-1, -1), 6.5),
                ("BOTTOMPADDING", (0, 0), (-1, 0), 8),
                ("TOPPADDING", (0, 0), (-1, 0), 8),
                ("TOPPADDING", (0, 1), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 1), (-1, -1), 4),
                ("LEFTPADDING", (0, 0), (-1, -1), 6),
                ("RIGHTPADDING", (0, 0), (-1, -1), 6),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [PDF_ROW_PRIMARY, PDF_ROW_SECONDARY]),
                ("GRID", (0, 0), (-1, -1), 0.5, PDF_BORDER),
                ("LINEBELOW", (0, 0), (-1, 0), 1, PDF_HEADER_BG),
            ]
        )
    )
    return table


def _append_dataframe_sections(
    elements: list[Flowable],
    df: pd.DataFrame,
    styles: StyleSheet1,
    available_width: float,
    section_label: str = "Data",
    row_limit: int | None = None,
) -> None:
    """Render a DataFrame into one or more page-friendly table sections."""
    if df.empty:
        return

    if row_limit and len(df) > row_limit:
        df = df.head(row_limit)
        elements.append(
            Paragraph(f"Showing first {row_limit} rows for readability.", styles["Italic"])
        )
        elements.append(Spacer(1, 8))

    total_columns = len(df.columns)
    chunks = _chunk_dataframe_columns(df, available_width)
    total_chunks = len(chunks)

    elements.append(Paragraph(f"Rows: {len(df)} | Columns: {total_columns}", styles["Normal"]))
    elements.append(Spacer(1, 10))

    start_column = 1
    for index, (chunk_columns, chunk_widths) in enumerate(chunks, 1):
        end_column = start_column + len(chunk_columns) - 1
        if total_chunks > 1:
            elements.append(
                Paragraph(
                    f"{section_label} columns {start_column}-{end_column} of {total_columns}",
                    styles["Heading3"],
                )
            )
            elements.append(Spacer(1, 8))

        table_data = [chunk_columns] + df[chunk_columns].values.tolist()
        elements.append(_build_data_table(table_data, chunk_widths))

        if index < total_chunks:
            elements.append(PageBreak())
        else:
            elements.append(Spacer(1, 14))

        start_column = end_column + 1


def create_report(
    title: str,
    data: pd.DataFrame | list | dict,
    output_path: Path | None = None,
    prefix: str = "report",
    include_timestamp: bool = True,
    screenshot_path: Path | None = None,
) -> Path:
    """
    Create a PDF report from data.

    Args:
        title: Report title
        data: DataFrame, list of dicts, or dict
        output_path: Full path or directory
        prefix: Filename prefix
        include_timestamp: Add timestamp to report
        screenshot_path: Optional screenshot to include
    """
    df = _normalize_dataframe(data)

    # Determine output path
    if output_path is None:
        output_path = EXPORTS_PDF_DIR

    if output_path.is_dir() or not output_path.suffix:
        output_path.mkdir(parents=True, exist_ok=True)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_path = output_path / f"{prefix}_{timestamp}.pdf"
    else:
        output_path.parent.mkdir(parents=True, exist_ok=True)

    # Create document
    doc = SimpleDocTemplate(
        str(output_path),
        pagesize=landscape(A4),
        rightMargin=30,
        leftMargin=30,
        topMargin=30,
        bottomMargin=30,
    )

    elements: list[Flowable] = []
    styles = _brand_styles()

    # Title
    title_style = ParagraphStyle(
        "CustomTitle",
        parent=styles["Heading1"],
        fontSize=18,
        spaceAfter=20,
        textColor=PDF_TITLE,
    )
    elements.append(Paragraph(title, title_style))

    # Timestamp
    if include_timestamp:
        timestamp_text = f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
        elements.append(Paragraph(timestamp_text, styles["Normal"]))
        elements.append(Spacer(1, 20))

    # Screenshot if provided
    if screenshot_path and screenshot_path.exists():
        img = Image(str(screenshot_path), width=6 * inch, height=4 * inch)
        elements.append(img)
        elements.append(Spacer(1, 20))

    available_width = landscape(A4)[0] - doc.leftMargin - doc.rightMargin

    # Table
    if not df.empty:
        _append_dataframe_sections(
            elements,
            df,
            styles,
            available_width,
            section_label="Report",
        )

    try:
        doc.build(elements)
    except Exception as ex:
        audit_event(
            "export_created",
            "failure",
            artifact_type="pdf",
            file_path=str(output_path),
            details={"error": str(ex)[:240]},
        )
        raise

    logger.info(f"Created PDF report: {output_path}")
    audit_event("export_created", "success", artifact_type="pdf", file_path=str(output_path))

    return output_path


def create_batch_report(batch_result: BatchRunResult) -> Path:
    """
    Create a consolidated PDF report for a batch of transactions.

    Args:
        batch_result: BatchResult object from batch_runner

    Returns:
        Path to generated PDF
    """
    output_dir = EXPORTS_PDF_DIR
    output_dir.mkdir(parents=True, exist_ok=True)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_path = output_dir / f"batch_{batch_result.batch_name}_{timestamp}.pdf"

    doc = SimpleDocTemplate(
        str(output_path),
        pagesize=landscape(A4),
        rightMargin=30,
        leftMargin=30,
        topMargin=30,
        bottomMargin=30,
    )

    elements: list[Flowable] = []
    styles = _brand_styles()
    available_width = landscape(A4)[0] - doc.leftMargin - doc.rightMargin

    title_style = ParagraphStyle(
        "BatchTitle",
        parent=styles["Heading1"],
        fontSize=20,
        spaceAfter=20,
        textColor=PDF_TITLE,
    )

    section_style = ParagraphStyle(
        "SectionHeader",
        parent=styles["Heading2"],
        fontSize=14,
        spaceAfter=10,
        spaceBefore=20,
        textColor=PDF_SECTION,
    )

    # Cover page
    elements.append(Paragraph(f"Batch Report: {batch_result.batch_name}", title_style))
    elements.append(Spacer(1, 10))

    # Summary info
    summary_data = [
        ["Start Time", batch_result.start_time.strftime("%Y-%m-%d %H:%M:%S")],
        [
            "End Time",
            batch_result.end_time.strftime("%Y-%m-%d %H:%M:%S") if batch_result.end_time else "N/A",
        ],
        ["Status", batch_result.status.upper()],
        ["Transactions", str(len(batch_result.transaction_results))],
        ["Successful", str(batch_result.success_count)],
        ["Failed", str(batch_result.error_count)],
    ]

    summary_table = Table(summary_data, colWidths=[150, 300])
    summary_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (0, -1), PDF_SUMMARY_LABEL_BG),
                ("BACKGROUND", (1, 0), (1, -1), PDF_SUMMARY_VALUE_BG),
                ("TEXTCOLOR", (0, 0), (-1, -1), PDF_TEXT),
                ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
                ("ALIGN", (0, 0), (-1, -1), "LEFT"),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("GRID", (0, 0), (-1, -1), 1, PDF_BORDER),
                ("PADDING", (0, 0), (-1, -1), 8),
            ]
        )
    )
    elements.append(summary_table)
    elements.append(Spacer(1, 30))

    # Per-transaction sections
    for tx_result in batch_result.transaction_results:
        # Transaction header
        status_color = PDF_SUCCESS if tx_result.status == "success" else PDF_ERROR
        elements.append(
            Paragraph(
                f"Transaction: {tx_result.tcode} - "
                f"<font color='{status_color.hexval()}'>{tx_result.status.upper()}</font>",
                section_style,
            )
        )

        # Error message if failed
        if tx_result.error:
            elements.append(
                Paragraph(
                    f"<font color='{PDF_ERROR.hexval()}'>Error: {tx_result.error}</font>",
                    styles["Normal"],
                )
            )
            elements.append(Spacer(1, 10))

        # Data table if available
        if tx_result.data is not None and not tx_result.data.empty:
            df = _normalize_dataframe(tx_result.data)
            _append_dataframe_sections(
                elements,
                df,
                styles,
                available_width,
                section_label=f"{tx_result.tcode} data",
                row_limit=20,
            )

        # Screenshot if available
        if tx_result.screenshot_path and tx_result.screenshot_path.exists():
            try:
                img = Image(str(tx_result.screenshot_path), width=6 * inch, height=3.5 * inch)
                elements.append(img)
            except Exception as e:
                logger.warning(f"Failed to add screenshot for {tx_result.tcode}: {e}")

        elements.append(Spacer(1, 20))

    try:
        doc.build(elements)
    except Exception as ex:
        audit_event(
            "export_created",
            "failure",
            artifact_type="pdf_batch",
            file_path=str(output_path),
            details={"error": str(ex)[:240]},
        )
        raise

    logger.info(f"Created batch PDF report: {output_path}")
    audit_event("export_created", "success", artifact_type="pdf_batch", file_path=str(output_path))

    return output_path
