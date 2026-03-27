"""
Batch configuration management.
"""

from dataclasses import dataclass, field
from typing import List, Optional
import logging

from src.config.loader import get_config_path, load_json, save_json

logger = logging.getLogger(__name__)

BATCHES_FILE = get_config_path("batches.json")


@dataclass
class Batch:
    """A batch of transactions to run together."""

    name: str
    transactions: List[str]
    schedule_times: List[str] = field(default_factory=list)
    enabled: bool = False

    @property
    def schedule(self) -> Optional[str]:
        """Return a compact schedule string for callers that still expect one."""
        return ",".join(self.schedule_times) if self.schedule_times else None

    def to_dict(self) -> dict:
        """Convert a batch to a persisted dictionary."""
        return {
            "name": self.name,
            "transactions": list(self.transactions),
            "schedule_times": list(self.schedule_times),
            "enabled": self.enabled,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Batch":
        """Create a batch from persisted data."""
        return cls(
            name=data.get("name", ""),
            transactions=data.get("transactions", []),
            schedule_times=data.get("schedule_times", []),
            enabled=bool(data.get("enabled", False)),
        )


def load_batches() -> List[Batch]:
    """Load all batches from config file."""
    data = load_json(BATCHES_FILE, {"batches": []})
    raw_batches = data.get("batches", []) if isinstance(data, dict) else []
    batches = [Batch.from_dict(batch) for batch in raw_batches if isinstance(batch, dict)]
    logger.info("Loaded %s batches", len(batches))
    return batches


def save_batches(batches: List[Batch]) -> bool:
    """Save all batches to config file."""
    success = save_json(BATCHES_FILE, {"batches": [batch.to_dict() for batch in batches]})
    if success:
        logger.info("Saved %s batches", len(batches))
    return success


def get_batch(name: str) -> Optional[Batch]:
    """Get a batch by name."""
    for batch in load_batches():
        if batch.name == name:
            return batch
    return None


def add_or_update_batch(batch: Batch) -> bool:
    """Add a new batch or update an existing one."""
    batches = load_batches()
    for index, existing in enumerate(batches):
        if existing.name == batch.name:
            batches[index] = batch
            return save_batches(batches)
    batches.append(batch)
    return save_batches(batches)


def delete_batch(name: str) -> bool:
    """Delete a batch by name."""
    batches = [batch for batch in load_batches() if batch.name != name]
    return save_batches(batches)


def get_scheduled_batches() -> List[Batch]:
    """Return all enabled batches with a schedule."""
    return [batch for batch in load_batches() if batch.enabled and batch.schedule_times]
