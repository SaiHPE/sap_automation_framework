"""Infrastructure registry for concrete SAP transaction handlers."""

from pathlib import Path

from src.domain.transactions import get_transaction_definition


def run_transaction(tcode: str, session: object) -> Path:
    """Execute a supported transaction handler."""
    normalized = get_transaction_definition(tcode).code

    if normalized == "SM50":
        from src.infrastructure.sap.transactions.sm50 import SM50Transaction

        return SM50Transaction.run(session)

    if normalized == "SM51":
        from src.infrastructure.sap.transactions.sm51 import SM51Transaction

        return SM51Transaction.run(session)

    if normalized == "ST06":
        from src.infrastructure.sap.transactions.st06 import ST06Transaction

        return ST06Transaction.run(session)

    if normalized == "DB02":
        from src.infrastructure.sap.transactions.db02 import DB02Transaction

        return DB02Transaction.run(session)

    raise ValueError(f"Unsupported transaction: {tcode}")
