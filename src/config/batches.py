"""
Batch configuration management.
Stores user-defined transaction batches with schedules.
"""
from dataclasses import dataclass, field, asdict
from typing import List, Optional
from pathlib import Path
import json
import logging

logger = logging.getLogger(__name__)

# Batch storage file
BATCHES_FILE = Path(__file__).parent.parent.parent / "config" / "batches.json"


@dataclass
class Batch:
    """A batch of transactions to run together."""
    name: str
    transactions: List[str]  # ["SM50", "SM21", "ST22"]
    schedule_times: List[str] = field(default_factory=list)  # ["08:30", "14:00"]
    enabled: bool = False
    
    @property
    def schedule(self) -> Optional[str]:
        """For backward compatibility with scheduler."""
        return ",".join(self.schedule_times) if self.schedule_times else None
    
    def to_dict(self) -> dict:
        return {
            "name": self.name,
            "transactions": self.transactions,
            "schedule_times": self.schedule_times,
            "enabled": self.enabled,
        }
    
    @classmethod
    def from_dict(cls, data: dict) -> "Batch":
        # Migration: convert old 'schedule' string to schedule_times list
        schedule_times = data.get("schedule_times", [])
        if not schedule_times and data.get("schedule"):
            # Migrate old format
            old_schedule = data.get("schedule", "")
            schedule_times = [t.strip() for t in old_schedule.split(",") if ":" in t.strip()]
        
        return cls(
            name=data.get("name", ""),
            transactions=data.get("transactions", []),
            schedule_times=schedule_times,
            enabled=data.get("enabled", False),
        )


def load_batches() -> List[Batch]:
    """Load all batches from config file."""
    BATCHES_FILE.parent.mkdir(parents=True, exist_ok=True)
    
    if not BATCHES_FILE.exists():
        return []
    
    try:
        data = json.loads(BATCHES_FILE.read_text(encoding="utf-8"))
        batches = [Batch.from_dict(b) for b in data.get("batches", [])]
        logger.info(f"Loaded {len(batches)} batches")
        return batches
    except Exception as e:
        logger.error(f"Failed to load batches: {e}")
        return []


def save_batches(batches: List[Batch]) -> bool:
    """Save all batches to config file."""
    BATCHES_FILE.parent.mkdir(parents=True, exist_ok=True)
    
    try:
        data = {"batches": [b.to_dict() for b in batches]}
        BATCHES_FILE.write_text(json.dumps(data, indent=2), encoding="utf-8")
        logger.info(f"Saved {len(batches)} batches")
        return True
    except Exception as e:
        logger.error(f"Failed to save batches: {e}")
        return False


def get_batch(name: str) -> Optional[Batch]:
    """Get a batch by name."""
    batches = load_batches()
    for batch in batches:
        if batch.name == name:
            return batch
    return None


def add_or_update_batch(batch: Batch) -> bool:
    """Add a new batch or update existing one."""
    batches = load_batches()
    
    # Check if exists
    for i, b in enumerate(batches):
        if b.name == batch.name:
            batches[i] = batch
            return save_batches(batches)
    
    # Add new
    batches.append(batch)
    return save_batches(batches)


def delete_batch(name: str) -> bool:
    """Delete a batch by name."""
    batches = load_batches()
    batches = [b for b in batches if b.name != name]
    return save_batches(batches)


def get_scheduled_batches() -> List[Batch]:
    """Get all batches that have a schedule and are enabled."""
    batches = load_batches()
    return [b for b in batches if b.schedule and b.enabled]
