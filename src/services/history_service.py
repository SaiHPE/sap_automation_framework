"""
Execution history management.
"""

from datetime import datetime, timedelta
from pathlib import Path
from typing import Iterable, List, Optional
from uuid import uuid4
import logging

from src.config.loader import get_config_path, load_json, save_json

logger = logging.getLogger(__name__)

HISTORY_FILE = get_config_path("execution_history.json")


def load_history() -> List[dict]:
    """Load execution history entries."""
    history = load_json(HISTORY_FILE, [])
    if not isinstance(history, list):
        return []
    return history


def save_history(history: List[dict]) -> bool:
    """Persist execution history entries."""
    return save_json(HISTORY_FILE, history)


def add_history_entry(
    transaction: str,
    status: str,
    excel: Optional[Path] = None,
    screenshot: Optional[Path] = None,
    pdf: Optional[Path] = None,
    error: Optional[str] = None,
    batch_name: Optional[str] = None,
) -> dict:
    """Create and persist a new history entry."""
    entry = {
        "id": str(uuid4()),
        "timestamp": datetime.now().isoformat(),
        "transaction": transaction,
        "status": status,
        "excel": str(excel) if excel else "",
        "screenshot": str(screenshot) if screenshot else "",
        "pdf": str(pdf) if pdf else "",
        "error": error or "",
        "batch": batch_name or "",
    }
    history = load_history()
    history.insert(0, entry)
    save_history(history)
    return entry


def delete_history_entry(entry_id: str) -> bool:
    """Delete a history entry by id."""
    history = load_history()
    updated = [entry for entry in history if entry.get("id") != entry_id]
    if len(updated) == len(history):
        return False
    return save_history(updated)


def clear_artifact_references(artifact_path: Path) -> bool:
    """Remove references to a deleted artifact from history entries."""
    normalized = str(Path(artifact_path))
    history = load_history()
    changed = False
    for entry in history:
        for field in ("excel", "screenshot", "pdf"):
            if entry.get(field) == normalized:
                entry[field] = ""
                changed = True
    return save_history(history) if changed else False


def prune_history(days: int) -> int:
    """Delete history entries older than the configured retention window."""
    cutoff = datetime.now() - timedelta(days=max(days, 0))
    history = load_history()
    updated = []
    removed = 0
    for entry in history:
        timestamp = entry.get("timestamp", "")
        try:
            created_at = datetime.fromisoformat(timestamp)
        except Exception:
            removed += 1
            continue
        if created_at >= cutoff:
            updated.append(entry)
        else:
            removed += 1
    if removed:
        save_history(updated)
    return removed


def iter_artifact_paths(entry: dict) -> Iterable[Path]:
    """Yield all artifact paths referenced by a history entry."""
    for field in ("excel", "screenshot", "pdf"):
        raw_path = entry.get(field)
        if raw_path:
            yield Path(raw_path)
