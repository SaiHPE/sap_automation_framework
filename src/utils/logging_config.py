"""Logging configuration for SAP Automation."""

from __future__ import annotations

import logging
from logging.handlers import TimedRotatingFileHandler

from src.domain.models import Settings
from src.utils.constants import LOGS_DIR


def setup_logging(
    name: str = "sap_automation",
    settings: Settings | None = None,
    console: bool = True,
) -> logging.Logger:
    """Set up logging with rotating file output."""
    settings = settings or Settings()

    root_logger = logging.getLogger()
    root_logger.setLevel(logging.INFO)

    if root_logger.handlers:
        root_logger.handlers.clear()

    formatter = logging.Formatter("%(asctime)s - %(name)s - %(levelname)s - %(message)s")

    log_file = LOGS_DIR / f"{name}.log"
    file_handler = TimedRotatingFileHandler(
        log_file,
        when="midnight",
        interval=1,
        backupCount=max(settings.debug_log_retention_days, 1),
        encoding="utf-8",
    )
    file_handler.setFormatter(formatter)
    root_logger.addHandler(file_handler)

    if console:
        console_handler = logging.StreamHandler()
        console_handler.setFormatter(formatter)
        root_logger.addHandler(console_handler)

    return logging.getLogger(name)
