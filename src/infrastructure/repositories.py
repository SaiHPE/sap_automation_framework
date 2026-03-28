"""JSON-backed repositories for profiles, batches, settings, and history."""

from __future__ import annotations

from dataclasses import asdict
from datetime import datetime, timedelta
from pathlib import Path

from src.config.loader import get_config_path, load_json, save_json
from src.domain.models import Batch, HistoryEntry, Profile, Settings
from src.utils.constants import APP_DATA_ROOT

PROFILES_FILE = get_config_path("profiles.json")
BATCHES_FILE = get_config_path("batches.json")
SETTINGS_FILE = get_config_path("settings.json")
HISTORY_FILE = get_config_path("execution_history.json")


def _profile_from_dict(data: dict) -> Profile | None:
    if not isinstance(data, dict):
        return None
    required = {
        "id",
        "name",
        "connection_id",
        "connection_name",
        "sid",
        "server",
        "client",
        "username",
        "language",
        "login_strategy",
    }
    if not required.issubset(data):
        return None
    profile = Profile(
        id=str(data.get("id", "")).strip(),
        name=str(data.get("name", "")).strip(),
        connection_id=str(data.get("connection_id", "")).strip(),
        connection_name=str(data.get("connection_name", "")).strip(),
        sid=str(data.get("sid", "")).strip(),
        server=str(data.get("server", "")).strip(),
        client=str(data.get("client", "100")).strip() or "100",
        username=str(data.get("username", "")).strip(),
        language=str(data.get("language", "EN")).strip().upper() or "EN",
        login_strategy=str(data.get("login_strategy", "")).strip(),
    )
    if not profile.id or not profile.name or not profile.connection_id or not profile.username:
        return None
    return profile


def _batch_from_dict(data: dict) -> Batch | None:
    if not isinstance(data, dict):
        return None
    required = {"id", "name", "profile_id", "transactions", "schedule_times", "enabled"}
    if not required.issubset(data):
        return None
    transactions = data.get("transactions", [])
    schedule_times = data.get("schedule_times", [])
    if not isinstance(transactions, list) or not isinstance(schedule_times, list):
        return None
    batch = Batch(
        id=str(data.get("id", "")).strip(),
        name=str(data.get("name", "")).strip(),
        profile_id=str(data.get("profile_id", "")).strip(),
        transactions=tuple(str(item).strip().upper() for item in transactions if item),
        schedule_times=tuple(str(item).strip() for item in schedule_times if item),
        enabled=bool(data.get("enabled", False)),
    )
    if not batch.id or not batch.name or not batch.profile_id or not batch.transactions:
        return None
    return batch


def _settings_from_dict(data: dict | None) -> Settings:
    settings = Settings.from_dict(data)
    if not settings.storage_root:
        return Settings.from_dict({"storage_root": str(APP_DATA_ROOT)})
    return settings


def _history_from_dict(data: dict) -> HistoryEntry | None:
    if not isinstance(data, dict):
        return None
    required = {"id", "timestamp", "transaction", "status"}
    if not required.issubset(data):
        return None
    return HistoryEntry(
        id=str(data.get("id", "")).strip(),
        timestamp=str(data.get("timestamp", "")).strip(),
        transaction=str(data.get("transaction", "")).strip(),
        status=str(data.get("status", "")).strip(),
        excel=str(data.get("excel", "")).strip(),
        screenshot=str(data.get("screenshot", "")).strip(),
        pdf=str(data.get("pdf", "")).strip(),
        error=str(data.get("error", "")).strip(),
        batch=str(data.get("batch", "")).strip(),
    )


class JsonProfileRepository:
    """Profile persistence using the new schema only."""

    def list_profiles(self) -> list[Profile]:
        data = load_json(PROFILES_FILE, {"profiles": []})
        raw_profiles = data.get("profiles", []) if isinstance(data, dict) else []
        return [profile for item in raw_profiles if (profile := _profile_from_dict(item))]

    def get_profile(self, profile_id: str) -> Profile | None:
        for profile in self.list_profiles():
            if profile.id == profile_id:
                return profile
        return None

    def save_profile(self, profile: Profile) -> None:
        profiles = self.list_profiles()
        updated: list[Profile] = []
        replaced = False
        for item in profiles:
            if item.id == profile.id:
                updated.append(profile)
                replaced = True
            else:
                updated.append(item)
        if not replaced:
            updated.append(profile)
        save_json(PROFILES_FILE, {"profiles": [asdict(item) for item in updated]})

    def delete_profile(self, profile_id: str) -> bool:
        current = self.list_profiles()
        profiles = [item for item in current if item.id != profile_id]
        if len(profiles) == len(current):
            return False
        return save_json(PROFILES_FILE, {"profiles": [asdict(item) for item in profiles]})


class JsonBatchRepository:
    """Batch persistence using the new schema only."""

    def list_batches(self) -> list[Batch]:
        data = load_json(BATCHES_FILE, {"batches": []})
        raw_batches = data.get("batches", []) if isinstance(data, dict) else []
        return [batch for item in raw_batches if (batch := _batch_from_dict(item))]

    def get_batch(self, batch_id: str) -> Batch | None:
        for batch in self.list_batches():
            if batch.id == batch_id:
                return batch
        return None

    def save_batch(self, batch: Batch) -> None:
        batches = self.list_batches()
        updated: list[Batch] = []
        replaced = False
        for item in batches:
            if item.id == batch.id:
                updated.append(batch)
                replaced = True
            else:
                updated.append(item)
        if not replaced:
            updated.append(batch)
        save_json(BATCHES_FILE, {"batches": [asdict(item) for item in updated]})

    def delete_batch(self, batch_id: str) -> bool:
        current = self.list_batches()
        batches = [item for item in current if item.id != batch_id]
        if len(batches) == len(current):
            return False
        return save_json(BATCHES_FILE, {"batches": [asdict(item) for item in batches]})


class JsonSettingsRepository:
    """Settings persistence."""

    def load(self) -> Settings:
        return _settings_from_dict(load_json(SETTINGS_FILE, {}))

    def save(self, settings: Settings) -> None:
        save_json(SETTINGS_FILE, asdict(settings))


class JsonHistoryRepository:
    """Execution history persistence."""

    def list_entries(self) -> list[HistoryEntry]:
        data = load_json(HISTORY_FILE, [])
        raw_entries = data if isinstance(data, list) else []
        return [entry for item in raw_entries if (entry := _history_from_dict(item))]

    def add_entry(self, entry: HistoryEntry) -> HistoryEntry:
        history = self.list_entries()
        history.insert(0, entry)
        save_json(HISTORY_FILE, [asdict(item) for item in history])
        return entry

    def delete_entry(self, entry_id: str) -> bool:
        current = self.list_entries()
        updated = [item for item in current if item.id != entry_id]
        if len(updated) == len(current):
            return False
        return save_json(HISTORY_FILE, [asdict(item) for item in updated])

    def clear_artifact_references(self, artifact_path: Path) -> bool:
        normalized = str(Path(artifact_path))
        changed = False
        updated: list[HistoryEntry] = []
        for entry in self.list_entries():
            next_entry = entry
            if entry.excel == normalized:
                next_entry_data = asdict(entry)
                next_entry_data["excel"] = ""
                next_entry = _history_from_dict(next_entry_data) or entry
                changed = True
            if entry.screenshot == normalized:
                next_entry_data = asdict(next_entry)
                next_entry_data["screenshot"] = ""
                next_entry = _history_from_dict(next_entry_data) or next_entry
                changed = True
            if entry.pdf == normalized:
                next_entry_data = asdict(next_entry)
                next_entry_data["pdf"] = ""
                next_entry = _history_from_dict(next_entry_data) or next_entry
                changed = True
            updated.append(next_entry)
        return save_json(HISTORY_FILE, [asdict(item) for item in updated]) if changed else False

    def prune_older_than(self, days: int) -> int:
        cutoff = datetime.now() - timedelta(days=max(days, 0))
        kept: list[HistoryEntry] = []
        removed = 0
        for entry in self.list_entries():
            try:
                created_at = datetime.fromisoformat(entry.timestamp)
            except Exception:
                removed += 1
                continue
            if created_at >= cutoff:
                kept.append(entry)
            else:
                removed += 1
        if removed:
            save_json(HISTORY_FILE, [asdict(item) for item in kept])
        return removed
