"""
PDF report generation.
"""
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, Image
from reportlab.lib.units import inch
from pathlib import Path
from datetime import datetime
from typing import Optional, Union, List
import pandas as pd
import logging

from src.utils.audit import audit_event
from src.utils.constants import EXPORTS_PDF_DIR

logger = logging.getLogger(__name__)


def create_report(title: str,
                  data: Union[pd.DataFrame, list, dict],
                  output_path: Optional[Path] = None,
                  prefix: str = "report",
                  include_timestamp: bool = True,
                  screenshot_path: Optional[Path] = None) -> Path:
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
    # Convert to DataFrame
    if isinstance(data, list):
        df = pd.DataFrame(data)
    elif isinstance(data, dict):
        df = pd.DataFrame([data])
    else:
        df = data
    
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
        bottomMargin=30
    )
    
    elements = []
    styles = getSampleStyleSheet()
    
    # Title
    title_style = ParagraphStyle(
        'CustomTitle',
        parent=styles['Heading1'],
        fontSize=18,
        spaceAfter=20
    )
    elements.append(Paragraph(title, title_style))
    
    # Timestamp
    if include_timestamp:
        timestamp_text = f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
        elements.append(Paragraph(timestamp_text, styles['Normal']))
        elements.append(Spacer(1, 20))
    
    # Screenshot if provided
    if screenshot_path and screenshot_path.exists():
        img = Image(str(screenshot_path), width=6*inch, height=4*inch)
        elements.append(img)
        elements.append(Spacer(1, 20))
    
    # Table
    if not df.empty:
        # Replace NaN/None with empty string and convert all to strings
        df = df.fillna('')
        df = df.astype(str)
        # Also replace 'nan' strings that might have been created
        df = df.replace('nan', '')
        df = df.replace('None', '')
        
        table_data = [df.columns.tolist()] + df.values.tolist()
        
        table = Table(table_data)
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 10),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
            ('FONTSIZE', (0, 1), (-1, -1), 8),
            ('GRID', (0, 0), (-1, -1), 1, colors.black),
        ]))
        elements.append(table)
    
    doc.build(elements)
    logger.info(f"Created PDF report: {output_path}")
    audit_event("export_created", "pdf", "success", file_path=str(output_path))
    
    return output_path


def create_batch_report(batch_result) -> Path:
    """
    Create a consolidated PDF report for a batch of transactions.
    
    Args:
        batch_result: BatchResult object from batch_runner
    
    Returns:
        Path to generated PDF
    """
    from src.services.batch_runner import BatchResult
    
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
        bottomMargin=30
    )
    
    elements = []
    styles = getSampleStyleSheet()
    
    title_style = ParagraphStyle(
        'BatchTitle',
        parent=styles['Heading1'],
        fontSize=20,
        spaceAfter=20,
        textColor=colors.darkblue
    )
    
    section_style = ParagraphStyle(
        'SectionHeader',
        parent=styles['Heading2'],
        fontSize=14,
        spaceAfter=10,
        spaceBefore=20,
        textColor=colors.darkblue
    )
    
    # Cover page
    elements.append(Paragraph(f"Batch Report: {batch_result.batch_name}", title_style))
    elements.append(Spacer(1, 10))
    
    # Summary info
    summary_data = [
        ["Start Time", batch_result.start_time.strftime("%Y-%m-%d %H:%M:%S")],
        ["End Time", batch_result.end_time.strftime("%Y-%m-%d %H:%M:%S") if batch_result.end_time else "N/A"],
        ["Status", batch_result.status.upper()],
        ["Transactions", str(len(batch_result.transaction_results))],
        ["Successful", str(batch_result.success_count)],
        ["Failed", str(batch_result.error_count)],
    ]
    
    summary_table = Table(summary_data, colWidths=[150, 300])
    summary_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (0, -1), colors.lightgrey),
        ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('GRID', (0, 0), (-1, -1), 1, colors.grey),
        ('PADDING', (0, 0), (-1, -1), 8),
    ]))
    elements.append(summary_table)
    elements.append(Spacer(1, 30))
    
    # Per-transaction sections
    for tx_result in batch_result.transaction_results:
        # Transaction header
        status_color = colors.green if tx_result.status == "success" else colors.red
        elements.append(Paragraph(
            f"Transaction: {tx_result.tcode} - "
            f"<font color='{status_color.hexval()}'>{tx_result.status.upper()}</font>",
            section_style
        ))
        
        # Error message if failed
        if tx_result.error:
            elements.append(Paragraph(
                f"<font color='red'>Error: {tx_result.error}</font>",
                styles['Normal']
            ))
            elements.append(Spacer(1, 10))
        
        # Data table if available
        if tx_result.data is not None and not tx_result.data.empty:
            df = tx_result.data.fillna('').astype(str).replace('nan', '').replace('None', '')
            
            # Limit columns for readability
            if len(df.columns) > 8:
                df = df.iloc[:, :8]
            
            # Limit rows
            if len(df) > 20:
                df = df.head(20)
            
            table_data = [df.columns.tolist()] + df.values.tolist()
            
            data_table = Table(table_data)
            data_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, 0), 9),
                ('FONTSIZE', (0, 1), (-1, -1), 7),
                ('BOTTOMPADDING', (0, 0), (-1, 0), 8),
                ('GRID', (0, 0), (-1, -1), 0.5, colors.black),
            ]))
            elements.append(data_table)
            elements.append(Spacer(1, 15))
        
        # Screenshot if available
        if tx_result.screenshot_path and tx_result.screenshot_path.exists():
            try:
                img = Image(str(tx_result.screenshot_path), width=6*inch, height=3.5*inch)
                elements.append(img)
            except Exception as e:
                logger.warning(f"Failed to add screenshot for {tx_result.tcode}: {e}")
        
        elements.append(Spacer(1, 20))
    
    doc.build(elements)
    logger.info(f"Created batch PDF report: {output_path}")
    audit_event("export_created", "pdf_batch", "success", file_path=str(output_path))
    
    return output_path
