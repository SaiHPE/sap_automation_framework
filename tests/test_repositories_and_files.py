import json
import os
from datetime import datetime, timedelta
from pathlib import Path

import pytest

import src.infrastructure.file_gateway as file_gateway_module
import src.infrastructure.repositories as repositories
from src.domain.models import FileCategory, HistoryEntry, Profile


def test_json_profile_repository_round_trips_and_ignores_invalid_entries(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(repositories, "PROFILES_FILE", tmp_path / "profiles.json")
    repo = repositories.JsonProfileRepository()
    profile = Profile(
        id="profile-1",
        name="PRD Ops",
        connection_id="conn-1",
        connection_name="PRD",
        sid="PRD",
        server="prd.example.local",
        client="100",
        username="demo",
        language="EN",
        login_strategy="existing_session",
    )

    repo.save_profile(profile)
    repositories.PROFILES_FILE.write_text(
        json.dumps(
            {
                "profiles": [
                    {"bad": True},
                    {
                        "id": "profile-1",
                        "name": "PRD Ops",
                        "connection_id": "conn-1",
                        "connection_name": "PRD",
                        "sid": "PRD",
                        "server": "prd.example.local",
                        "client": "100",
                        "username": "demo",
                        "language": "EN",
                        "login_strategy": "existing_session",
                    },
                ]
            },
            indent=2,
        ),
        encoding="utf-8",
    )

    loaded = repo.list_profiles()
    assert [item.id for item in loaded] == ["profile-1"]
    assert loaded[0].name == "PRD Ops"
    assert repo.delete_profile("missing-profile") is False


def test_json_history_repository_clears_artifact_references(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(repositories, "HISTORY_FILE", tmp_path / "history.json")
    repo = repositories.JsonHistoryRepository()
    entry = HistoryEntry(
        id="entry-1",
        timestamp=datetime.now().isoformat(),
        transaction="SM50",
        status="Success",
        excel=str(tmp_path / "export.xlsx"),
        screenshot=str(tmp_path / "screen.png"),
        pdf="",
        error="",
        batch="",
    )
    repo.add_entry(entry)

    assert repo.clear_artifact_references(Path(entry.excel))

    loaded = repo.list_entries()
    assert loaded[0].excel == ""
    assert loaded[0].screenshot == entry.screenshot


def test_managed_file_gateway_filters_lock_files_and_old_files(tmp_path: Path) -> None:
    class TestManagedFileGateway(file_gateway_module.ManagedFileGateway):
        def folder_for_category(self, category: FileCategory) -> Path:
            return tmp_path

    gateway = TestManagedFileGateway()

    valid = tmp_path / "ST06_20260327.xlsx"
    lock_file = tmp_path / ".~lock.ST06_20260327.xlsx#"
    temp_file = tmp_path / "~$ST06_20260327.xlsx"
    valid.write_text("real", encoding="utf-8")
    lock_file.write_text("lock", encoding="utf-8")
    temp_file.write_text("tmp", encoding="utf-8")

    old_file = tmp_path / "old.xlsx"
    old_file.write_text("old", encoding="utf-8")
    old_time = datetime.now() - timedelta(days=10)
    ts = old_time.timestamp()
    old_file.touch()
    Path(old_file).stat()

    os.utime(old_file, (ts, ts))

    files = gateway.list_files("excel", limit=10)
    assert [item.path.name for item in files] == ["ST06_20260327.xlsx", "old.xlsx"]

    removed = gateway.delete_files_older_than(tmp_path, days=5)
    assert removed == 1
    assert not old_file.exists()
