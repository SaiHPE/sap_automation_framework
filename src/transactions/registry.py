"""Registry for supported SAP transactions."""

from dataclasses import dataclass


@dataclass(frozen=True)
class TransactionDefinition:
    """Metadata describing a supported SAP transaction."""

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


def get_transaction_definition(tcode: str) -> TransactionDefinition:
    """Return metadata for a supported transaction code."""
    normalized = (tcode or "").strip().upper()
    for item in SUPPORTED_TRANSACTIONS:
        if item.code == normalized:
            return item
    raise ValueError(f"Unsupported transaction: {tcode}")


def run_transaction(tcode: str, session):
    """Execute a supported transaction handler."""
    normalized = get_transaction_definition(tcode).code

    if normalized == "SM50":
        from src.transactions.sm50 import SM50Transaction

        return SM50Transaction.run(session)

    if normalized == "SM51":
        from src.transactions.sm51 import SM51Transaction

        return SM51Transaction.run(session)

    if normalized == "ST06":
        from src.transactions.st06 import ST06Transaction

        return ST06Transaction.run(session)

    if normalized == "DB02":
        from src.transactions.db02 import DB02Transaction

        return DB02Transaction.run(session)

    raise ValueError(f"Unsupported transaction: {tcode}")
