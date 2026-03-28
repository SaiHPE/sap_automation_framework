"""Windows Credential Manager adapter."""

from src.core.credentials import (
    check_keyring_backend,
    delete_password,
    get_password,
    store_password,
)
from src.domain.models import CredentialStatus, HealthStatus


class CredentialManagerStore:
    """Credential storage backed by the keyring Windows backend."""

    def health(self) -> HealthStatus:
        status = check_keyring_backend()
        return HealthStatus(
            available=status.available,
            source=status.backend_name,
            reason=status.reason,
        )

    def status(self, profile_id: str) -> CredentialStatus:
        health = self.health()
        if not health.available:
            return CredentialStatus(
                available=False,
                has_password=False,
                message=f"Stored passwords unavailable: {health.reason or 'Keyring unavailable'}",
            )
        if not profile_id:
            return CredentialStatus(
                available=True,
                has_password=False,
                message=(
                    "Save the profile first, then add a stored password "
                    "if you want to use that strategy."
                ),
            )
        has_password = bool(get_password(profile_id))
        return CredentialStatus(
            available=True,
            has_password=has_password,
            message=(
                "Stored password is ready in Windows Credential Manager."
                if has_password
                else "No stored password exists for this profile yet."
            ),
        )

    def get_password(self, profile_id: str) -> str:
        return get_password(profile_id) or ""

    def set_password(self, profile_id: str, password: str) -> None:
        store_password(profile_id, password)

    def delete_password(self, profile_id: str) -> bool:
        return delete_password(profile_id)
