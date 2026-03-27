"""
Application settings for storage, retention, and audit behavior.
"""

from dataclasses import dataclass, asdict
from typing import Optional

from src.config.loader import get_config_path, load_json, save_json
from src.utils.constants import APP_DATA_ROOT

SETTINGS_FILE = get_config_path("settings.json")


@dataclass
class Settings:
    """Runtime settings persisted in the managed config folder."""

    storage_root: str = str(APP_DATA_ROOT)
    export_retention_days: int = 30
    history_retention_days: int = 90
    debug_log_retention_days: int = 30
    windows_event_logging_enabled: bool = True

    def to_dict(self) -> dict:
        """Convert settings to a JSON-serializable dictionary."""
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Optional[dict]) -> "Settings":
        """Create settings from persisted data."""
        data = data or {}
        return cls(
            storage_root=data.get("storage_root", str(APP_DATA_ROOT)),
            export_retention_days=int(data.get("export_retention_days", 30)),
            history_retention_days=int(data.get("history_retention_days", 90)),
            debug_log_retention_days=int(data.get("debug_log_retention_days", 30)),
            windows_event_logging_enabled=bool(data.get("windows_event_logging_enabled", True)),
        )


def load_settings() -> Settings:
    """Load persisted settings or create defaults."""
    return Settings.from_dict(load_json(SETTINGS_FILE, {}))


def save_settings(settings: Settings) -> bool:
    """Persist settings to disk."""
    return save_json(SETTINGS_FILE, settings.to_dict())
