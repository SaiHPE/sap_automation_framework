"""
Connection profile management.
"""
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import List, Optional
from src.config.loader import load_json, save_json, get_config_path

PROFILES_FILE = get_config_path("profiles.json")


@dataclass
class Profile:
    """SAP connection profile."""
    
    name: str
    system: str  # SAP Logon connection id, UUID, name, or SID
    client: str = "100"
    user: str = ""
    password: str = ""  # TODO: Use keyring for secure storage
    language: str = "EN"
    
    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return asdict(self)
    
    @classmethod
    def from_dict(cls, data: dict) -> "Profile":
        """Create Profile from dictionary."""
        return cls(
            name=data.get('name', ''),
            system=data.get('system', ''),
            client=data.get('client', '100'),
            user=data.get('user', ''),
            password=data.get('password', ''),
            language=data.get('language', 'EN')
        )


def load_profiles() -> List[Profile]:
    """Load all profiles from file."""
    data = load_json(PROFILES_FILE, [])
    return [Profile.from_dict(p) for p in data if isinstance(p, dict)]


def save_profiles(profiles: List[Profile]) -> bool:
    """Save profiles to file."""
    data = [p.to_dict() for p in profiles]
    return save_json(PROFILES_FILE, data)


def get_profile_by_name(name: str) -> Optional[Profile]:
    """Find profile by name."""
    profiles = load_profiles()
    for p in profiles:
        if p.name == name:
            return p
    return None


def add_or_update_profile(profile: Profile) -> bool:
    """Add or update a profile."""
    profiles = load_profiles()
    
    # Check if exists
    for i, p in enumerate(profiles):
        if p.name == profile.name:
            profiles[i] = profile
            return save_profiles(profiles)
    
    # Add new
    profiles.append(profile)
    return save_profiles(profiles)
