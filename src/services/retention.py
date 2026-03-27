"""
Retention cleanup for local exports, history, and debug logs.
"""

from datetime import datetime, timedelta
from pathlib import Path
import logging

from src.config.settings import Settings, load_settings
from src.services.history_service import prune_history
from src.utils.audit import audit_event
from src.utils.constants import EXPORTS_DIR, LOGS_DIR

logger = logging.getLogger(__name__)


def _delete_files_older_than(root: Path, days: int) -> int:
    """Delete files older than the retention cutoff."""
    if days < 0 or not root.exists():
        return 0

    cutoff = datetime.now() - timedelta(days=days)
    removed = 0
    for path in root.rglob("*"):
        if not path.is_file():
            continue
        modified = datetime.fromtimestamp(path.stat().st_mtime)
        if modified < cutoff:
            try:
                path.unlink()
                removed += 1
            except Exception:
                logger.debug("Failed to delete expired file: %s", path, exc_info=True)
    return removed


def run_retention_cleanup(settings: Settings = None, trigger_mode: str = "manual") -> dict:
    """Run local retention cleanup and return a small summary."""
    settings = settings or load_settings()

    removed_exports = _delete_files_older_than(EXPORTS_DIR, settings.export_retention_days)
    removed_logs = _delete_files_older_than(LOGS_DIR, settings.debug_log_retention_days)
    removed_history = prune_history(settings.history_retention_days)

    summary = {
        "exports_removed": removed_exports,
        "logs_removed": removed_logs,
        "history_removed": removed_history,
    }

    logger.info("Retention cleanup complete: %s", summary)
    audit_event(
        action="retention_cleanup",
        result="success",
        trigger_mode=trigger_mode,
        details=summary,
    )
    return summary
