"""
Connection profile management.
"""

from dataclasses import dataclass, asdict
from typing import List, Optional

from src.config.loader import get_config_path, load_json, save_json
from src.core.credentials import AUTH_MODE_MANUAL, SUPPORTED_AUTH_MODES

PROFILES_FILE = get_config_path("profiles.json")


@dataclass
class Profile:
    """SAP connection profile without persisted secrets."""

    name: str
    system: str
    sid: str = ""
    client: str = "100"
    user: str = ""
    language: str = "EN"
    auth_mode: str = AUTH_MODE_MANUAL
    credential_ref: str = ""

    def to_dict(self) -> dict:
        """Convert to dictionary."""
        data = asdict(self)
        if data["auth_mode"] not in SUPPORTED_AUTH_MODES:
            data["auth_mode"] = AUTH_MODE_MANUAL
        return data

    @classmethod
    def from_dict(cls, data: dict) -> "Profile":
        """Create Profile from persisted data."""
        auth_mode = data.get("auth_mode", AUTH_MODE_MANUAL)
        if auth_mode not in SUPPORTED_AUTH_MODES:
            auth_mode = AUTH_MODE_MANUAL
        return cls(
            name=data.get("name", ""),
            system=data.get("system", ""),
            sid=data.get("sid", ""),
            client=data.get("client", "100"),
            user=data.get("user", ""),
            language=data.get("language", "EN"),
            auth_mode=auth_mode,
            credential_ref=data.get("credential_ref", ""),
        )


def load_profiles() -> List[Profile]:
    """Load all profiles from file."""
    data = load_json(PROFILES_FILE, [])
    if not isinstance(data, list):
        return []
    return [Profile.from_dict(p) for p in data if isinstance(p, dict)]


def save_profiles(profiles: List[Profile]) -> bool:
    """Save profiles to disk."""
    data = [p.to_dict() for p in profiles]
    return save_json(PROFILES_FILE, data)


def get_profile_by_name(name: str) -> Optional[Profile]:
    """Find profile by name."""
    for profile in load_profiles():
        if profile.name == name:
            return profile
    return None


def add_or_update_profile(profile: Profile) -> bool:
    """Add a new profile or overwrite an existing one."""
    profiles = load_profiles()
    for index, existing in enumerate(profiles):
        if existing.name == profile.name:
            profiles[index] = profile
            return save_profiles(profiles)
    profiles.append(profile)
    return save_profiles(profiles)


def delete_profile(name: str) -> bool:
    """Delete a saved profile."""
    profiles = [profile for profile in load_profiles() if profile.name != name]
    return save_profiles(profiles)
