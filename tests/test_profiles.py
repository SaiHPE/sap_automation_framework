import json
from types import SimpleNamespace

from src.core.credentials import AUTH_MODE_MANUAL, AUTH_MODE_STORED
import src.config.profiles as profiles


def test_profile_from_dict_falls_back_to_manual_auth_mode():
    profile = profiles.Profile.from_dict(
        {
            "name": "Prod",
            "system": "PRD",
            "auth_mode": "invalid-mode",
        }
    )

    assert profile.auth_mode == AUTH_MODE_MANUAL


def test_add_update_and_delete_profile_round_trip(tmp_path, monkeypatch):
    monkeypatch.setattr(profiles, "PROFILES_FILE", tmp_path / "profiles.json")

    first = profiles.Profile(name="Prod", system="PRD", user="demo")
    updated = profiles.Profile(name="Prod", system="PRD", user="updated")

    assert profiles.add_or_update_profile(first)
    assert [profile.user for profile in profiles.load_profiles()] == ["demo"]

    assert profiles.add_or_update_profile(updated)
    assert [profile.user for profile in profiles.load_profiles()] == ["updated"]

    assert profiles.delete_profile("Prod")
    assert profiles.load_profiles() == []


def test_load_profiles_migrates_legacy_passwords_to_keyring(tmp_path, monkeypatch):
    storage_path = tmp_path / "profiles.json"
    storage_path.write_text(
        json.dumps(
            [
                {
                    "name": "Prod",
                    "system": "PRD",
                    "user": "demo",
                    "password": "secret-value",
                }
            ]
        ),
        encoding="utf-8",
    )

    migrated = {}

    monkeypatch.setattr(profiles, "PROFILES_FILE", storage_path)
    monkeypatch.setattr(
        profiles,
        "check_keyring_backend",
        lambda: SimpleNamespace(available=True, backend_name="tests.backend"),
    )
    monkeypatch.setattr(
        profiles,
        "store_password",
        lambda credential_ref, password: migrated.setdefault(credential_ref, password),
    )

    loaded = profiles.load_profiles()

    assert len(loaded) == 1
    assert loaded[0].auth_mode == AUTH_MODE_STORED
    assert loaded[0].credential_ref == "Prod"
    assert loaded[0].legacy_password == ""
    assert migrated == {"Prod": "secret-value"}

    persisted = json.loads(storage_path.read_text(encoding="utf-8"))
    assert persisted == [
        {
            "name": "Prod",
            "system": "PRD",
            "sid": "",
            "client": "100",
            "user": "demo",
            "language": "EN",
            "auth_mode": AUTH_MODE_STORED,
            "credential_ref": "Prod",
        }
    ]
