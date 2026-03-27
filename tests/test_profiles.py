from src.core.credentials import AUTH_MODE_MANUAL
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
