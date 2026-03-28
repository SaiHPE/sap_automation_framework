"""
Windows Credential Manager integration via keyring.
"""

from dataclasses import dataclass
from typing import Optional
import logging

import keyring
from keyring.errors import KeyringError, PasswordDeleteError

logger = logging.getLogger(__name__)

KEYRING_SERVICE_PREFIX = "sap-automation"
KEYRING_ACCOUNT_NAME = "sap-password"


@dataclass
class KeyringStatus:
    """Outcome of a keyring backend health check."""

    available: bool
    backend_name: str
    reason: str = ""


def build_credential_ref(profile_id: str) -> str:
    """Return the stable key used for a profile credential."""
    return (profile_id or "").strip()


def _service_name(profile_id: str) -> str:
    """Build the keyring service name for a profile id."""
    return f"{KEYRING_SERVICE_PREFIX}/profile/{build_credential_ref(profile_id)}"


def check_keyring_backend() -> KeyringStatus:
    """Verify that a usable keyring backend is available."""
    try:
        backend = keyring.get_keyring()
        backend_name = f"{backend.__class__.__module__}.{backend.__class__.__name__}"
        priority = getattr(backend, "priority", 0)
        if priority and priority > 0:
            return KeyringStatus(True, backend_name)
        return KeyringStatus(False, backend_name, "No usable Windows credential backend found")
    except Exception as exc:
        logger.exception("Keyring backend check failed")
        return KeyringStatus(False, "unavailable", str(exc))


def store_password(profile_id: str, password: str) -> None:
    """Persist a password in Windows Credential Manager."""
    keyring.set_password(_service_name(profile_id), KEYRING_ACCOUNT_NAME, password)


def get_password(profile_id: str) -> Optional[str]:
    """Fetch a password from Windows Credential Manager."""
    return keyring.get_password(_service_name(profile_id), KEYRING_ACCOUNT_NAME)


def delete_password(profile_id: str) -> bool:
    """Delete a password from Windows Credential Manager."""
    try:
        keyring.delete_password(_service_name(profile_id), KEYRING_ACCOUNT_NAME)
        return True
    except PasswordDeleteError:
        return False
    except KeyringError:
        logger.debug("Failed to delete keyring credential", exc_info=True)
        return False
