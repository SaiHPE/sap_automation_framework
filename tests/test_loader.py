from pathlib import Path

from src.config.loader import load_json, save_json


def test_load_json_returns_default_when_file_is_missing(tmp_path: Path) -> None:
    path = tmp_path / "missing.json"

    assert load_json(path, default={"status": "missing"}) == {"status": "missing"}


def test_save_json_creates_parent_directories_and_round_trips(tmp_path: Path) -> None:
    path = tmp_path / "nested" / "settings.json"
    payload = {"storage_root": "C:/Temp", "export_retention_days": 7}

    assert save_json(path, payload)
    assert load_json(path) == payload


def test_load_json_returns_default_when_content_is_invalid(tmp_path: Path) -> None:
    path = tmp_path / "broken.json"
    path.write_text("{invalid", encoding="utf-8")

    assert load_json(path, default=[]) == []
