"""Transaction metadata available to the application and UI."""

from dataclasses import dataclass


@dataclass(slots=True, frozen=True)
class TransactionDefinition:
    """Supported SAP transaction metadata."""

    code: str
    label: str

    @property
    def option_text(self) -> str:
        return f"{self.code} - {self.label}"


SUPPORTED_TRANSACTIONS = (
    TransactionDefinition("SM50", "Work Process Overview"),
    TransactionDefinition("SM51", "Application Server Overview"),
    TransactionDefinition("ST06", "Operating System Monitor"),
    TransactionDefinition("DB02", "DBA Cockpit Databases"),
)

SUPPORTED_TRANSACTION_CODES = tuple(item.code for item in SUPPORTED_TRANSACTIONS)


def get_transaction_definition(code: str) -> TransactionDefinition:
    """Return metadata for a supported transaction code."""
    normalized = (code or "").strip().upper()
    for item in SUPPORTED_TRANSACTIONS:
        if item.code == normalized:
            return item
    raise ValueError(f"Unsupported transaction: {code}")
