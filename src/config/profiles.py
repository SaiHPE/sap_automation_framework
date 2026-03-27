"""
Connection profile management.
"""

from dataclasses import dataclass, asdict
import logging
from typing import List, Optional

from src.config.loader import get_config_path, load_json, save_json
from src.core.credentials import (
    AUTH_MODE_MANUAL,
    AUTH_MODE_STORED,
    SUPPORTED_AUTH_MODES,
    build_credential_ref,
    check_keyring_backend,
    store_password,
)

PROFILES_FILE = get_config_path("profiles.json")
logger = logging.getLogger(__name__)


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
    legacy_password: str = ""

    def to_dict(self) -> dict:
        """Convert to dictionary."""
        data = asdict(self)
        data.pop("legacy_password", None)
        if data["auth_mode"] not in SUPPORTED_AUTH_MODES:
            data["auth_mode"] = AUTH_MODE_MANUAL
        return data

    @classmethod
    def from_dict(cls, data: dict) -> "Profile":
        """Create Profile from persisted data."""
        legacy_password = data.get("password", "")
        auth_mode = data.get("auth_mode")
        if auth_mode not in SUPPORTED_AUTH_MODES:
            auth_mode = (
                AUTH_MODE_STORED
                if legacy_password or data.get("credential_ref")
                else AUTH_MODE_MANUAL
            )
        return cls(
            name=data.get("name", ""),
            system=data.get("system", ""),
            sid=data.get("sid", ""),
            client=data.get("client", "100"),
            user=data.get("user", ""),
            language=data.get("language", "EN"),
            auth_mode=auth_mode,
            credential_ref=data.get("credential_ref", ""),
            legacy_password=legacy_password,
        )


def _migrate_legacy_profile_secrets(profiles: List[Profile]) -> List[Profile]:
    """Move any legacy plaintext profile password into Windows Credential Manager."""
    if not profiles:
        return profiles

    keyring_status = check_keyring_backend()
    if not keyring_status.available:
        return profiles

    changed = False
    for profile in profiles:
        if profile.credential_ref and profile.auth_mode == AUTH_MODE_MANUAL:
            profile.auth_mode = AUTH_MODE_STORED
            changed = True

        if not profile.legacy_password:
            continue

        credential_ref = profile.credential_ref or build_credential_ref(profile.name)
        if not credential_ref:
            continue

        try:
            store_password(credential_ref, profile.legacy_password)
            profile.credential_ref = credential_ref
            profile.auth_mode = AUTH_MODE_STORED
            profile.legacy_password = ""
            changed = True
        except Exception:
            logger.warning(
                "Failed to migrate legacy profile password for %s into Windows Credential Manager",
                profile.name or "unnamed-profile",
                exc_info=True,
            )

    if changed:
        save_profiles(profiles)

    return profiles


def load_profiles() -> List[Profile]:
    """Load all profiles from file."""
    data = load_json(PROFILES_FILE, [])
    if not isinstance(data, list):
        return []
    profiles = [Profile.from_dict(p) for p in data if isinstance(p, dict)]
    return _migrate_legacy_profile_secrets(profiles)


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
