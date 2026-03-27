"""
Packaged-app smoke test for Windows Credential Manager access.
"""

from pathlib import Path
import sys
from uuid import uuid4

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.core.credentials import (
    check_keyring_backend,
    delete_password,
    get_password,
    store_password,
)


def main() -> int:
    """Verify keyring read/write/delete lifecycle."""
    status = check_keyring_backend()
    print(f"backend={status.backend_name}")
    if not status.available:
        print(f"error={status.reason}")
        return 1

    credential_ref = f"smoke-test-{uuid4()}"
    secret = f"secret-{uuid4()}"
    store_password(credential_ref, secret)

    loaded = get_password(credential_ref)
    if loaded != secret:
        print("error=round-trip mismatch")
        delete_password(credential_ref)
        return 1

    delete_password(credential_ref)
    after_delete = get_password(credential_ref)
    if after_delete:
        print("error=credential still present after delete")
        return 1

    print("result=ok")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
